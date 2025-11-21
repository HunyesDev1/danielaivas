# Discord Moderation Bot

## Overview
A full-featured Discord moderation bot built with Python and discord.py 2.6.4. This bot provides comprehensive moderation commands with rich embed responses and robust error handling.

## Features

### Moderation Commands
All commands use the `?` prefix and return rich embed messages:

- **?timeout @user minutes reason** - Temporarily timeout a member (uses moderate_members permission)
- **?untimeout @user** - Remove timeout from a member
- **?ban @user reason** - Permanently ban a member from the server
- **?kick @user reason** - Kick a member from the server
- **?unban username#0000** - Unban a previously banned user
- **?purge amount** - Delete a specified number of messages (1-100)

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

### 2. Add Bot Token to Replit
1. Click on the "Secrets" tab in Replit (lock icon in left sidebar)
2. Add a new secret:
   - Key: `DISCORD_TOKEN`
   - Value: Your Discord bot token from step 1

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

```
?timeout @spammer 60 Spamming in general chat
?ban @rulebreaker Repeated violations of server rules
?kick @troublemaker Warning for inappropriate behavior
?untimeout @user
?unban baduser#1234
?purge 50
```

## Recent Changes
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
