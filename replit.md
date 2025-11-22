# Discord Moderation & AI Bot

## Overview
A full-featured Discord bot built with Python and discord.py 2.6.4. This bot provides comprehensive moderation commands with rich embed responses, robust error handling, and AI-powered question answering using OpenAI's GPT-4.

## Features

### Moderation Commands
All commands use the `?` prefix and return rich embed messages:

- **?timeout @user minutes reason** - Temporarily timeout a member (uses moderate_members permission)
- **?untimeout @user** - Remove timeout from a member
- **?ban @user reason** - Permanently ban a member from the server
- **?kick @user reason** - Kick a member from the server
- **?unban username#0000** - Unban a previously banned user
- **?purge amount** - Delete a specified number of messages (1-100)

### AI Commands
AI-powered auto-reply in a designated channel:

- **?setknowledge <text>** - (Admin only) Set the knowledge base text that the AI will use to answer questions
- **?addknowledge <text>** - (Admin only) Add/append text to the existing knowledge base
- **?clearknowledge** - (Admin only) Clear the entire knowledge base
- **?setaichannel #channel** - (Admin only) Set the channel where the AI automatically replies to all messages

### How AI Works
In the designated AI channel:
- The bot listens to every message
- If the answer is in the knowledge base, it replies with a plain text message
- If the answer is not in the knowledge base, the bot stays silent
- Replies use pure text (no embeds) and reply directly to the message sender

## Usage Example
```
?setknowledge Our server is about gaming. We host tournaments every Friday at 8 PM EST. Main games are Valorant and League of Legends.
?setaichannel #questions
[In #questions channel, someone asks: "When are tournaments?"]
[Bot replies: "Tournaments are hosted every Friday at 8 PM EST."]
[Someone asks: "What's the server address?"]
[Bot stays silent because that's not in the knowledge base]
```

### Embed Features
Each command returns a detailed embed showing:
- Action performed
- Moderator who executed the command
- Target user
- Reason (if provided)
- Duration (for timeout commands)
- Timestamp
- Color-coded success/error states (green for success, red for errors)

### Error Handling
Comprehensive error handling for:
- Missing bot permissions
- Missing user permissions
- Role hierarchy violations (cannot moderate users with higher/equal roles)
- Server owner protection
- Invalid targets or parameters
- Discord API errors

## Setup Instructions

### 1. Create Discord Bot
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Create a new application
3. Go to the "Bot" tab and create a bot
4. Enable these Privileged Gateway Intents:
   - Server Members Intent
   - Message Content Intent
5. Copy the bot token

### 2. Add Secrets to Replit
1. Click on the "Secrets" tab in Replit (lock icon in left sidebar)
2. Add these secrets:
   - Key: `DISCORD_TOKEN`
     Value: Your Discord bot token from step 1
   - Key: `GEMINI_API_KEY`
     Value: Your free Google Gemini API key from https://aistudio.google.com/apikey (no credit card required, completely free)

### 3. Invite Bot to Server
Generate an invite link with these permissions:
- Administrator (recommended) OR the following specific permissions:
  - Moderate Members
  - Ban Members
  - Kick Members
  - Manage Messages

Minimum required scopes:
- `bot`
- `applications.commands` (for future slash commands)

### 4. Run the Bot
Click the "Run" button at the top of Replit. The bot will start and show:
```
Bot is ready! Logged in as <BotName> (ID: <BotID>)
------
```

## Technical Details

### Dependencies
- Python 3.11
- discord.py 2.6.4
- google-genai 1.52.0 (Google's Gemini API client)
- Built-in Python modules: os, datetime, typing

### Configuration
- Command Prefix: `?`
- Intents: members, message_content
- Bot runs continuously until stopped

### Project Structure
```
.
├── main.py          # Main bot code with all commands and logic
├── .gitignore       # Python gitignore configuration
├── replit.md        # This documentation file
└── pyproject.toml   # Python dependencies (auto-generated)
```

### Permissions Required
The bot needs these Discord permissions to function:
- **Moderate Members** - For timeout/untimeout commands
- **Ban Members** - For ban/unban commands
- **Kick Members** - For kick command
- **Manage Messages** - For purge command
- **Read Messages/View Channels** - To see commands
- **Send Messages** - To respond with embeds
- **Embed Links** - To send rich embeds

## Usage Examples

### Moderation Commands
```
?timeout @spammer 60 Spamming in general chat
?ban @rulebreaker Repeated violations of server rules
?kick @troublemaker Warning for inappropriate behavior
?untimeout @user
?unban baduser#1234
?purge 50
```

### AI Commands
```
?setknowledge Our server is a gaming community. We host weekly tournaments every Friday at 8 PM EST. Our main games are Valorant and League of Legends. New members get a special role after being active for 7 days.

?ask What time are the tournaments?
?ask What games does this server focus on?
?ask How do I get the special member role?
```

## Recent Changes
- **2024-11-22 (Latest)**: Converted to slash commands with advanced reporting
  - All commands now use slash commands (/)
  - Added `/setreportchannel` to designate where unanswered questions are reported
  - When a question isn't answered, bot replies "Not according to my knowledge, no." and sends report
  - Added `/viewknowledge` to see the complete knowledge base
  - Added `/help` command to view all available commands
  - Added `/status` command to check bot configuration
  - Unanswered questions include full details: user, channel, server, message ID
  - Data persistence implemented with bot_data.json (survives bot restarts)
  - All data automatically saves when commands are used
- **2024-11-22**: Converted all commands to slash commands
  - Migrated from prefix commands (?) to slash commands (/)
  - Enhanced embeds and messaging throughout
- **2024-11-22**: Switched to Google Gemini for permanently free AI
  - Replaced OpenAI with Google Gemini API (permanently free, no credit card required)
  - Updated all AI commands to use google-genai library
- **2024-11-21**: Initial bot creation with all core moderation features
  - Implemented timeout, untimeout, ban, kick, unban, and purge commands
  - Added comprehensive error handling and permission checks
  - Created rich embed responses for all commands
  - Set up proper intents configuration for members and message content

## User Preferences
None specified yet.

## Project Architecture
- **Single-file architecture**: All bot logic contained in main.py for simplicity
- **Command-based bot**: Uses discord.py's commands extension
- **Error handling**: Both try/except blocks and command error handlers for comprehensive coverage
- **Type safety**: Full type hints using typing module
- **Security**: Token loaded from environment variable, never hardcoded

## Future Enhancements
Potential features to add:
- Warning system with database tracking
- Moderation logging channel
- Role management commands
- Auto-moderation (spam detection, word filters)
- Moderation history per user
- Slash commands (Discord's new command system)
