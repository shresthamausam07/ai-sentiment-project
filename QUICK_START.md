# Quick Start Guide

Get your Sentiment Analysis Web Application running in under 5 minutes!

## ⚡ Quick Setup

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application
```bash
python app.py
```

### 3. Access the Web App
Open your browser and go to:
```
http://localhost:5001
```

That's it! 🎉 Your application is ready to use!

## 🎯 First Time Setup

### What You Can Do Immediately:

#### Sentiment Analysis
1. Click on the **Sentiment Analysis** tab
2. Type or paste any text for analysis
3. Choose between VADER, RoBERTa, or both models
4. Click "Analyze Sentiment" to see results

#### Try Fake Review Detection
1. Switch to the **Fake Detection** tab
2. Enter a review text (try: "THIS PRODUCT IS AMAZING!!!!! BUY IT NOW!!!!")
3. Add a star rating (1-5)
4. Click "Detect Fake Review"

#### Test File Upload
1. Go to **Batch Analysis** tab
2. Switch to **File Upload** method
3. Upload the sample CSV file: `sample_reviews.csv`
4. Click "Analyze Batch" to see comprehensive results

## 📁 Included Test Files

We've included sample files to test all features:

- **`sample_reviews.csv`**: 20 sample reviews with ratings
- **`sample_reviews.txt`**: 21 sample reviews (one per line)

These files contain mixed sentiments and some obvious fake reviews for testing.

## 🚀 Advanced Setup

### For RoBERTa Model Support (Optional)
Uncomment these lines in `requirements.txt`:
```txt
transformers>=4.20.0
torch>=1.12.0
```

Then install:
```bash
pip install -r requirements.txt
```

### Production Deployment
For production deployment, see the full README.md file for detailed instructions.

## 🎨 Features Overview

### Three Main Analysis Tabs:

1. **Sentiment Analysis**
   - Compare VADER vs RoBERTa models
   - Side-by-side results display
   - Detailed sentiment metrics

2. **Fake Detection**
   - Advanced fake review algorithm
   - Analyzes text patterns and consistency
   - Provides reasoning for decisions

3. **Batch Analysis**
   - Process multiple texts at once
   - File upload (CSV, TXT, Excel)
   - Comprehensive statistics dashboard

### Key Features:
- ✅ **Responsive Design**: Works on all devices
- ✅ **Real-time Analysis**: Instant feedback
- ✅ **Professional UI**: Clean, modern interface
- ✅ **File Support**: Multiple file formats
- ✅ **Error Handling**: User-friendly messages
- ✅ **Loading States**: Professional progress indicators

## 🔧 Troubleshooting

### Common Issues:

#### "Port already in use"
```bash
# Kill any existing Flask processes
pkill -f python app.py
# Then try again
python app.py
```

#### ModuleNotFoundError
```bash
# Install missing dependencies
pip install -r requirements.txt
```

#### File Upload Issues
- Check file size (max 16MB)
- Verify file format (CSV, TXT, XLS, XLSX)
- Ensure file contains text content

## 📱 Browser Compatibility

Works best with:
- Chrome 90+
- Firefox 88+
- Safari 14+
- Edge 90+

## 🎯 Pro Tips

### For Best Results:

1. **Sentiment Analysis**: Use both models for comparison
2. **Fake Detection**: Provide ratings for better accuracy
3. **Batch Analysis**: Start with small files first
4. **File Upload**: Organize data with clear text columns

### Keyboard Shortcuts:
- **Ctrl+Enter**: Quick analysis in any tab

## 📞 Need Help?

- Check the full README.md for detailed documentation
- Review the sample files for testing examples
- All features are designed to be intuitive and self-explanatory

Happy analyzing! 🚀