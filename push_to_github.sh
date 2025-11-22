#!/bin/bash

echo "================================"
echo "🚀 GitHub Push Setup for Daniel AI Bot"
echo "================================"
echo ""

# Check if git is configured
if ! git config user.name &> /dev/null; then
    echo "⚠️  Git not configured yet. Setting up..."
    git config --global user.name "Discord Bot User"
    git config --global user.email "bot@example.com"
    echo "✅ Git configured!"
else
    echo "✅ Git already configured"
fi

echo ""
echo "Current git status:"
git status

echo ""
echo "================================"
echo "📋 NEXT STEPS:"
echo "================================"
echo ""
echo "1. Go to github.com and create an account (if you don't have one)"
echo ""
echo "2. Create a new repository:"
echo "   - Click + → New repository"
echo "   - Name: discord-ai-bot"
echo "   - Click Create (don't initialize with README)"
echo ""
echo "3. Copy the HTTPS link from GitHub (looks like):"
echo "   https://github.com/YOUR_USERNAME/discord-ai-bot.git"
echo ""
echo "4. Run this command in the console (replace the link with yours):"
echo "   git remote add origin https://github.com/YOUR_USERNAME/discord-ai-bot.git"
echo ""
echo "5. Then run:"
echo "   git add . && git commit -m 'Initial bot setup' && git branch -M main && git push -u origin main"
echo ""
echo "6. It will ask for your GitHub password - use a Personal Access Token instead:"
echo "   Go to: github.com/settings/tokens"
echo "   Click 'Generate new token'"
echo "   Check 'repo' permission"
echo "   Copy and paste that token as your password"
echo ""
echo "================================"
