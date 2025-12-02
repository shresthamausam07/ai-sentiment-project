"""
Flask Web Application for Sentiment Analysis
A more customizable web app with HTML/CSS/JS frontend
"""

from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from werkzeug.utils import secure_filename
import pandas as pd
import numpy as np
import re
import os
import sys
import json
from datetime import datetime
import csv
import io

app = Flask(__name__)
CORS(app)  # Enable CORS for API calls

# File upload configuration
UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'csv', 'txt', 'xlsx', 'xls'}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH

# Create upload folder if it doesn't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    """Check if file has allowed extension"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_text_from_file(file):
    """Extract text content from uploaded file"""
    try:
        if file.filename.endswith('.csv'):
            # Handle CSV file
            content = file.read().decode('utf-8')
            file.seek(0)  # Reset file pointer

            # Try to detect delimiter
            sample = content[:1024]
            sniffer = csv.Sniffer()
            delimiter = sniffer.sniff(sample).delimiter

            df = pd.read_csv(file, delimiter=delimiter)

            # Extract text from common columns
            text_columns = []
            for col in df.columns:
                if any(keyword in col.lower() for keyword in ['text', 'review', 'comment', 'description', 'content']):
                    text_columns.append(col)

            if not text_columns:
                # Fallback to first string column
                for col in df.columns:
                    if df[col].dtype == 'object':
                        text_columns.append(col)
                        break

            if text_columns:
                texts = df[text_columns[0]].dropna().astype(str).tolist()
                return texts[:100]  # Limit to first 100 entries
            else:
                return []

        elif file.filename.endswith('.txt'):
            # Handle text file
            content = file.read().decode('utf-8')
            file.seek(0)
            # Split by lines and filter empty lines
            texts = [line.strip() for line in content.split('\n') if line.strip()]
            return texts[:100]  # Limit to first 100 lines

        elif file.filename.endswith(('.xlsx', '.xls')):
            # Handle Excel file
            df = pd.read_excel(file)

            # Extract text from common columns
            text_columns = []
            for col in df.columns:
                if any(keyword in col.lower() for keyword in ['text', 'review', 'comment', 'description', 'content']):
                    text_columns.append(col)

            if not text_columns:
                # Fallback to first string column
                for col in df.columns:
                    if df[col].dtype == 'object':
                        text_columns.append(col)
                        break

            if text_columns:
                texts = df[text_columns[0]].dropna().astype(str).tolist()
                return texts[:100]  # Limit to first 100 entries
            else:
                return []

    except Exception as e:
        print(f"Error extracting text from file: {e}")
        return []

# Initialize VADER
vader = SentimentIntensityAnalyzer()

# Initialize RoBERTa (optional)
roberta_model = None
roberta_available = False

try:
    from transformers import pipeline
    import torch
    
    device = "cuda" if torch.cuda.is_available() else "cpu"
    model_name = "cardiffnlp/twitter-roberta-base-sentiment-latest"
    
    roberta_model = pipeline(
        "sentiment-analysis",
        model=model_name,
        tokenizer=model_name,
        device=0 if device == "cuda" else -1,
        return_all_scores=True,
        truncation=True,
        max_length=512
    )
    roberta_available = True
except Exception as e:
    print(f"RoBERTa not available: {e}")
    roberta_available = False

# Load dataset for fake review detection
try:
    df = pd.read_csv('Data/AmazonElectronics_reviews_balanced.csv')
    # Sample subset for faster processing
    df_sample = df.sample(n=1000, random_state=42) if len(df) > 1000 else df
    dataset_available = True
except Exception as e:
    print(f"Dataset not available: {e}")
    df = None
    df_sample = None
    dataset_available = False

# Enhanced analysis functions
def parse_helpful(helpful_raw):
    """Parse helpful votes from raw data"""
    try:
        if pd.isna(helpful_raw) or helpful_raw == '':
            return {'helpful_count': 0, 'helpful_total': 0, 'helpful_ratio': 0.0}
        if isinstance(helpful_raw, str):
            # Remove brackets and split
            helpful_clean = helpful_raw.strip('[]').replace(' ', '')
            if ',' in helpful_clean:
                helpful_parts = helpful_clean.split(',')
                helpful_count = int(helpful_parts[0]) if helpful_parts[0].isdigit() else 0
                helpful_total = int(helpful_parts[1]) if helpful_parts[1].isdigit() else 0
            else:
                helpful_count = int(helpful_clean) if helpful_clean.isdigit() else 0
                helpful_total = helpful_count
        else:
            helpful_count = int(helpful_raw)
            helpful_total = helpful_count

        helpful_ratio = helpful_count / helpful_total if helpful_total > 0 else 0.0
        return {
            'helpful_count': helpful_count,
            'helpful_total': helpful_total,
            'helpful_ratio': helpful_ratio
        }
    except:
        return {'helpful_count': 0, 'helpful_total': 0, 'helpful_ratio': 0.0}

def analyze_review(text, score=None, helpful_raw=None):
    """Comprehensive review analysis"""

    # Sentiment analysis
    vader_scores = vader.polarity_scores(text)
    sentiment = "Positive" if vader_scores['compound'] >= 0.05 else "Negative" if vader_scores['compound'] <= -0.05 else "Neutral"

    # Parse helpful votes
    helpful_data = parse_helpful(helpful_raw)

    # Text analysis
    word_count = len(text.split())
    char_count = len(text)
    exclamation_count = text.count('!')
    question_count = text.count('?')
    uppercase_ratio = sum(1 for c in text if c.isupper()) / len(text) if text else 0

    # Fake review indicators
    fake_indicators = {
        'word_count': word_count,
        'char_count': char_count,
        'exclamation_count': exclamation_count,
        'question_count': question_count,
        'uppercase_ratio': uppercase_ratio,
        'helpful_ratio': helpful_data['helpful_ratio'],
        'sentiment_score': vader_scores['compound'],
        'score': score
    }

    # Simple fake detection logic
    fake_score = 0
    fake_reasons = []

    if word_count < 10:
        fake_score += 0.3
        fake_reasons.append("Very short review")
    elif word_count > 200:
        fake_score += 0.2
        fake_reasons.append("Unusually long review")

    if exclamation_count > 3:
        fake_score += 0.3
        fake_reasons.append("Excessive exclamation marks")

    if uppercase_ratio > 0.3:
        fake_score += 0.2
        fake_reasons.append("Excessive capitalization")

    if helpful_data['helpful_ratio'] < 0.3 and helpful_data['helpful_total'] > 10:
        fake_score += 0.3
        fake_reasons.append("Low helpfulness ratio")

    if score == 5 and vader_scores['compound'] < 0.5:
        fake_score += 0.4
        fake_reasons.append("High rating but negative sentiment")
    elif score == 1 and vader_scores['compound'] > -0.5:
        fake_score += 0.4
        fake_reasons.append("Low rating but positive sentiment")

    # Determine if likely fake
    is_fake = fake_score > 0.6
    fake_probability = min(fake_score * 100, 95)

    return {
        'sentiment': sentiment,
        'compound': vader_scores['compound'],
        'positive': vader_scores['pos'],
        'negative': vader_scores['neg'],
        'neutral': vader_scores['neu'],
        'helpful_count': helpful_data['helpful_count'],
        'helpful_total': helpful_data['helpful_total'],
        'helpful_ratio': helpful_data['helpful_ratio'],
        'score': score,
        'word_count': word_count,
        'char_count': char_count,
        'is_fake': is_fake,
        'fake_score': fake_score,
        'fake_probability': fake_probability,
        'fake_reasons': fake_reasons,
        'text_analysis': {
            'exclamation_count': exclamation_count,
            'question_count': question_count,
            'uppercase_ratio': uppercase_ratio
        }
    }

def analyze_text_batch(texts):
    """Analyze multiple texts at once"""
    results = []
    for text in texts:
        if text.strip():
            result = analyze_review(text)
            results.append(result)
    return results

# Helper functions
def get_vader_prediction(text):
    """Get VADER sentiment prediction"""
    scores = vader.polarity_scores(text)
    compound = scores['compound']
    
    if compound >= 0.05:
        sentiment = "Positive"
    elif compound <= -0.05:
        sentiment = "Negative"
    else:
        sentiment = "Neutral"
    
    return {
        "sentiment": sentiment,
        "compound": compound,
        "positive": scores['pos'],
        "negative": scores['neg'],
        "neutral": scores['neu']
    }

def map_roberta_to_sentiment(label):
    """Map RoBERTa labels to our sentiment classes"""
    label_lower = label.lower()
    if 'positive' in label_lower or 'pos' in label_lower:
        return 'Positive'
    elif 'negative' in label_lower or 'neg' in label_lower:
        return 'Negative'
    elif 'neutral' in label_lower or 'neu' in label_lower:
        return 'Neutral'
    else:
        return 'Neutral'

def get_roberta_prediction(text):
    """Get RoBERTa sentiment prediction"""
    if not roberta_available:
        return None
    
    try:
        result = roberta_model(text, truncation=True, max_length=512)
        
        if isinstance(result[0], list):
            scores = {item['label']: item['score'] for item in result[0]}
            predicted_label = max(scores, key=scores.get)
            confidence = scores[predicted_label]
        else:
            predicted_label = result[0]['label']
            confidence = result[0]['score']
        
        sentiment = map_roberta_to_sentiment(predicted_label)
        return {
            "sentiment": sentiment,
            "confidence": confidence
        }
    except Exception as e:
        return None

# Routes
@app.route('/')
def index():
    """Main page"""
    return render_template('index.html', roberta_available=roberta_available)

@app.route('/api/analyze', methods=['POST'])
def analyze():
    """API endpoint for sentiment analysis"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        model = data.get('model', 'vader')  # 'vader', 'roberta', or 'both'
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
        
        result = {}
        
        # VADER analysis
        if model in ['vader', 'both']:
            result['vader'] = get_vader_prediction(text)
        
        # RoBERTa analysis
        if model in ['roberta', 'both'] and roberta_available:
            result['roberta'] = get_roberta_prediction(text)
        elif model == 'roberta' and not roberta_available:
            return jsonify({"error": "RoBERTa model not available"}), 503
        
        return jsonify(result)
    
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "healthy",
        "vader": "available",
        "roberta": "available" if roberta_available else "unavailable",
        "dataset": "available" if dataset_available else "unavailable"
    })

@app.route('/api/comprehensive-analysis', methods=['POST'])
def comprehensive_analysis():
    """Comprehensive review analysis including fake detection"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        score = data.get('score', None)
        helpful_raw = data.get('helpful_raw', None)

        if not text:
            return jsonify({"error": "No text provided"}), 400

        result = analyze_review(text, score, helpful_raw)

        # Add RoBERTa analysis if available
        if roberta_available:
            roberta_result = get_roberta_prediction(text)
            result['roberta'] = roberta_result

        return jsonify(result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/fake-detection', methods=['POST'])
def fake_detection():
    """Fake review detection endpoint"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        score = data.get('score', None)
        helpful_raw = data.get('helpful_raw', None)

        if not text:
            return jsonify({"error": "No text provided"}), 400

        result = analyze_review(text, score, helpful_raw)

        # Return only fake detection related data
        fake_result = {
            'is_fake': result['is_fake'],
            'fake_score': result['fake_score'],
            'fake_probability': result['fake_probability'],
            'fake_reasons': result['fake_reasons'],
            'text_analysis': result['text_analysis'],
            'word_count': result['word_count'],
            'char_count': result['char_count']
        }

        return jsonify(fake_result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/helpfulness-analysis', methods=['POST'])
def helpfulness_analysis():
    """Helpfulness analysis endpoint"""
    try:
        data = request.get_json()
        text = data.get('text', '')
        score = data.get('score', None)
        helpful_raw = data.get('helpful_raw', None)

        if not text:
            return jsonify({"error": "No text provided"}), 400

        result = analyze_review(text, score, helpful_raw)

        # Return only helpfulness related data
        helpful_result = {
            'helpful_count': result['helpful_count'],
            'helpful_total': result['helpful_total'],
            'helpful_ratio': result['helpful_ratio'],
            'word_count': result['word_count'],
            'char_count': result['char_count'],
            'sentiment': result['sentiment'],
            'compound': result['compound']
        }

        return jsonify(helpful_result)

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/batch-analysis', methods=['POST'])
def batch_analysis():
    """Batch analysis for multiple texts"""
    try:
        data = request.get_json()
        texts = data.get('texts', [])

        if not texts:
            return jsonify({"error": "No texts provided"}), 400

        if len(texts) > 100:  # Limit batch size
            return jsonify({"error": "Maximum 100 texts allowed per batch"}), 400

        results = analyze_text_batch(texts)

        # Summary statistics
        total_analyzed = len(results)
        positive_count = sum(1 for r in results if r['sentiment'] == 'Positive')
        negative_count = sum(1 for r in results if r['sentiment'] == 'Negative')
        neutral_count = sum(1 for r in results if r['sentiment'] == 'Neutral')
        fake_count = sum(1 for r in results if r['is_fake'])
        avg_word_count = sum(r['word_count'] for r in results) / total_analyzed if total_analyzed > 0 else 0

        summary = {
            'total_analyzed': total_analyzed,
            'sentiment_breakdown': {
                'positive': positive_count,
                'negative': negative_count,
                'neutral': neutral_count
            },
            'fake_reviews': fake_count,
            'fake_percentage': (fake_count / total_analyzed * 100) if total_analyzed > 0 else 0,
            'average_word_count': round(avg_word_count, 1)
        }

        return jsonify({
            'summary': summary,
            'results': results
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/upload-file', methods=['POST'])
def upload_file():
    """Handle file upload for batch analysis"""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file provided"}), 400

        file = request.files['file']

        if file.filename == '':
            return jsonify({"error": "No file selected"}), 400

        if not allowed_file(file.filename):
            return jsonify({"error": "File type not allowed. Allowed types: CSV, TXT, XLS, XLSX"}), 400

        # Extract text from file
        texts = extract_text_from_file(file)

        if not texts:
            return jsonify({"error": "No text content found in file. Please check your file format."}), 400

        if len(texts) > 100:
            texts = texts[:100]  # Limit to first 100 texts

        # Analyze extracted texts
        results = analyze_text_batch(texts)

        # Summary statistics
        total_analyzed = len(results)
        positive_count = sum(1 for r in results if r['sentiment'] == 'Positive')
        negative_count = sum(1 for r in results if r['sentiment'] == 'Negative')
        neutral_count = sum(1 for r in results if r['sentiment'] == 'Neutral')
        fake_count = sum(1 for r in results if r['is_fake'])
        avg_word_count = sum(r['word_count'] for r in results) / total_analyzed if total_analyzed > 0 else 0

        summary = {
            'total_analyzed': total_analyzed,
            'file_type': file.filename.rsplit('.', 1)[1].upper(),
            'sentiment_breakdown': {
                'positive': positive_count,
                'negative': negative_count,
                'neutral': neutral_count
            },
            'fake_reviews': fake_count,
            'fake_percentage': (fake_count / total_analyzed * 100) if total_analyzed > 0 else 0,
            'average_word_count': round(avg_word_count, 1)
        }

        return jsonify({
            'summary': summary,
            'results': results,
            'extracted_texts': texts  # Return the extracted texts for display
        })

    except Exception as e:
        return jsonify({"error": f"Error processing file: {str(e)}"}), 500

@app.route('/api/sample-reviews', methods=['GET'])
def get_sample_reviews():
    """Get sample reviews from dataset"""
    try:
        if not dataset_available:
            return jsonify({"error": "Dataset not available"}), 503

        n = request.args.get('n', 10, type=int)
        if n > 50:
            n = 50  # Limit to prevent large responses

        sample_df = df_sample.sample(n=min(n, len(df_sample)), random_state=42)

        reviews = []
        for _, row in sample_df.iterrows():
            review = {
                'text': row['Text'] if pd.notna(row['Text']) else '',
                'summary': row['Summary'] if pd.notna(row['Summary']) else '',
                'score': row['Score'] if pd.notna(row['Score']) else None,
                'helpful_raw': row['HelpfulRaw'] if pd.notna(row['HelpfulRaw']) else None,
                'sentiment': row['Sentiment'] if pd.notna(row['Sentiment']) else None
            }
            reviews.append(review)

        return jsonify({'reviews': reviews})

    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    os.makedirs('templates', exist_ok=True)
    os.makedirs('static', exist_ok=True)
    
    app.run(debug=True, host='0.0.0.0', port=5001)

