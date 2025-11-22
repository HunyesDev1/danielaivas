import os
import json
import discord
from discord.ext import commands
from discord import app_commands
from typing import Optional
from google import genai

DATA_FILE = "bot_data.json"

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='?', intents=intents)

gemini_api_key = os.environ.get("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=gemini_api_key) if gemini_api_key else None

knowledge_base = ""
ai_channel_id = None
report_channel_id = None

DOWNLOAD_LINK = "https://www.meta.com/en-gb/experiences/monkey-buddys/5282789891825317/?srsltid=AfmBOortkDhAGp6DnzSazrAy9dxur1UNIwgFlcUS0v_IWoNTS8cvwjgf"

def load_data():
    global knowledge_base, ai_channel_id, report_channel_id
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
                knowledge_base = data.get("knowledge_base", "")
                ai_channel_id = data.get("ai_channel_id", None)
                report_channel_id = data.get("report_channel_id", None)
        except:
            pass

def save_data():
    with open(DATA_FILE, 'w') as f:
        json.dump({
            "knowledge_base": knowledge_base,
            "ai_channel_id": ai_channel_id,
            "report_channel_id": report_channel_id
        }, f)

@bot.event
async def on_ready():
    load_data()
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} command(s)')
    except Exception as e:
        print(f"Failed to sync commands: {e}")
    
    if bot.user:
        print(f'Bot is ready! Logged in as {bot.user.name} (ID: {bot.user.id})')
        print('------')

def is_support_question(question: str) -> bool:
    """Check if question is related to Monkey Buddys support"""
    support_keywords = [
        "monkey buddys", "how to", "where", "what", "when", "gameplay",
        "game", "feature", "item", "menu", "account", "friend", "lobby", "mode",
        "earn", "money", "job", "map", "cabin", "mall", "instruction", "tutorial",
        "problem", "issue", "help", "can", "do", "access", "play", "join", "download", "install"
    ]
    question_lower = question.lower()
    return any(keyword in question_lower for keyword in support_keywords)

def is_download_question(question: str) -> bool:
    """Check if question is specifically about downloading"""
    download_keywords = ["download", "where to download", "how to download", "install monkey", "get monkey"]
    question_lower = question.lower()
    return any(keyword in question_lower for keyword in download_keywords)

@bot.event
async def on_message(message):
    global ai_channel_id, knowledge_base, report_channel_id
    
    if message.author == bot.user:
        return
    
    if ai_channel_id and message.channel.id == ai_channel_id and knowledge_base:
        # Check if it's a download question
        if is_download_question(message.content):
            embed = discord.Embed(
                title="📥 Download Monkey Buddys",
                description="You can download Monkey Buddys using one of these methods:",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(
                name="Option 1: Direct Link",
                value=f"[Click here to download]({DOWNLOAD_LINK})",
                inline=False
            )
            embed.add_field(
                name="Option 2: App Lab",
                value="Search for **Monkey Buddys** on Meta App Lab (VR)",
                inline=False
            )
            embed.set_footer(text=f"Question from {message.author.display_name}", icon_url=message.author.display_avatar.url)
            await message.reply(embed=embed, mention_author=False)
            return
        
        # Check if it's a support-related question
        if not is_support_question(message.content):
            # Off-topic, don't reply
            return
        
        async with message.channel.typing():
            def get_ai_response():
                try:
                    return gemini_client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=f"You are a helpful assistant. Answer questions based on this information:\n\n{knowledge_base}\n\nIf the user's question cannot be answered from this information, respond with 'NOT_IN_KB' (this is a marker, don't show this to the user).\n\nUser question: {message.content}"
                    )
                except Exception as e:
                    print(f"Gemini API Error: {e}")
                    return None
            
            try:
                if not gemini_client:
                    await message.reply("⚠️ AI is not configured.", mention_author=False)
                    return
                
                response = await bot.loop.run_in_executor(None, get_ai_response)
                
                if response is None:
                    return
                
                answer = response.text
                
                if "NOT_IN_KB" in answer:
                    # Create a contextual response
                    question_lower = message.content.lower()
                    
                    if any(word in question_lower for word in ["download", "get", "install"]):
                        response_text = "I don't have specific details about that. Try searching for **Monkey Buddys** on Meta App Lab or visit the download page!"
                    elif any(word in question_lower for word in ["how", "do", "tutorial", "guide"]):
                        response_text = "I don't have information about that. Try checking the in-game tutorial or settings!"
                    elif any(word in question_lower for word in ["price", "cost", "money", "buy"]):
                        response_text = "I don't have that pricing information. Check the shop or your account settings!"
                    elif any(word in question_lower for word in ["account", "username", "profile"]):
                        response_text = "I don't have details about that. Check your Meta account settings!"
                    else:
                        response_text = "I'm not sure about that one! 🤔 Feel free to ask something else or check the in-game menus."
                    
                    await message.reply(response_text, mention_author=False)
                    
                    if report_channel_id:
                        try:
                            report_channel = bot.get_channel(report_channel_id)
                            if report_channel:
                                embed = discord.Embed(
                                    title="📋 Unanswered Question Report",
                                    description=message.content,
                                    color=discord.Color.orange(),
                                    timestamp=discord.utils.utcnow()
                                )
                                embed.add_field(name="Asked by", value=f"{message.author.mention} ({message.author})", inline=False)
                                embed.add_field(name="Channel", value=message.channel.mention, inline=False)
                                embed.add_field(name="Server", value=message.guild.name, inline=False)
                                embed.set_footer(text=f"Message ID: {message.id}")
                                
                                await report_channel.send(embed=embed)
                        except Exception as e:
                            print(f"Failed to send report: {e}")
                else:
                    if len(answer) > 1024:
                        embed = discord.Embed(
                            title="📚 Answer",
                            description=answer,
                            color=discord.Color.blue(),
                            timestamp=discord.utils.utcnow()
                        )
                        embed.set_footer(text=f"Question from {message.author.display_name}", icon_url=message.author.display_avatar.url)
                        await message.reply(embed=embed, mention_author=False)
                    else:
                        await message.reply(answer, mention_author=False)
            except Exception as e:
                print(f"Error in AI response: {e}")
                await message.reply(f"❌ Error generating response: {str(e)}", mention_author=False)
    else:
        await bot.process_commands(message)

# ========== SLASH COMMANDS ==========

@bot.tree.command(name="setknowledge", description="Set the AI knowledge base")
@app_commands.checks.has_permissions(administrator=True)
async def setknowledge_slash(interaction: discord.Interaction, text: str):
    global knowledge_base
    knowledge_base = text
    save_data()
    
    embed = discord.Embed(
        title="✅ Knowledge Base Set",
        description=f"Successfully set the AI knowledge base with {len(text)} characters.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Updated by", value=interaction.user.mention, inline=False)
    embed.add_field(name="Preview", value=text[:200] + ("..." if len(text) > 200 else ""), inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="addknowledge", description="Add to the AI knowledge base")
@app_commands.checks.has_permissions(administrator=True)
async def addknowledge_slash(interaction: discord.Interaction, text: str):
    global knowledge_base
    knowledge_base += "\n" + text if knowledge_base else text
    save_data()
    
    embed = discord.Embed(
        title="✅ Knowledge Base Updated",
        description=f"Successfully added {len(text)} characters to the AI knowledge base.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Updated by", value=interaction.user.mention, inline=False)
    embed.add_field(name="Added Text Preview", value=text[:200] + ("..." if len(text) > 200 else ""), inline=False)
    embed.add_field(name="Total Knowledge Base Size", value=f"{len(knowledge_base)} characters", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="clearknowledge", description="Clear the AI knowledge base")
@app_commands.checks.has_permissions(administrator=True)
async def clearknowledge_slash(interaction: discord.Interaction):
    global knowledge_base
    knowledge_base = ""
    save_data()
    
    embed = discord.Embed(
        title="✅ Knowledge Base Cleared",
        description="The AI knowledge base has been successfully cleared.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Cleared by", value=interaction.user.mention, inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="setaichannel", description="Set the channel where AI replies to messages")
@app_commands.checks.has_permissions(administrator=True)
async def setaichannel_slash(interaction: discord.Interaction, channel: discord.TextChannel):
    global ai_channel_id
    ai_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ AI Channel Set",
        description=f"The AI will now reply to all messages in {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=interaction.user.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    if not knowledge_base:
        embed.add_field(name="⚠️ Warning", value="Knowledge base is empty! Use `/setknowledge` to add information before testing.", inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="setreportchannel", description="Set the channel where unanswered questions are reported")
@app_commands.checks.has_permissions(administrator=True)
async def setreportchannel_slash(interaction: discord.Interaction, channel: discord.TextChannel):
    global report_channel_id
    report_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ Report Channel Set",
        description=f"Unanswered questions will now be reported to {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=interaction.user.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="viewknowledge", description="View the complete AI knowledge base")
@app_commands.checks.has_permissions(administrator=True)
async def viewknowledge_slash(interaction: discord.Interaction):
    if not knowledge_base:
        embed = discord.Embed(
            title="📚 Knowledge Base",
            description="The knowledge base is currently empty.",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        await interaction.response.send_message(embed=embed)
        return
    
    if len(knowledge_base) > 4096:
        embed = discord.Embed(
            title="📚 Knowledge Base (Part 1)",
            description=knowledge_base[:4096],
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Total Size", value=f"{len(knowledge_base)} characters", inline=False)
        await interaction.response.send_message(embed=embed)
        
        remaining = knowledge_base[4096:]
        while len(remaining) > 0:
            chunk = remaining[:4096]
            remaining = remaining[4096:]
            embed = discord.Embed(
                title="📚 Knowledge Base (Continued)",
                description=chunk,
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await interaction.channel.send(embed=embed)
    else:
        embed = discord.Embed(
            title="📚 Knowledge Base",
            description=knowledge_base,
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Total Size", value=f"{len(knowledge_base)} characters", inline=False)
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="help", description="View all available commands")
async def help_slash(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🤖 Bot Commands",
        description="Here are all available commands:",
        color=discord.Color.blurple(),
        timestamp=discord.utils.utcnow()
    )
    
    embed.add_field(
        name="🧠 AI & Knowledge Base",
        value="`/setknowledge` - Set the knowledge base\n`/addknowledge` - Add to knowledge base\n`/clearknowledge` - Clear knowledge base\n`/viewknowledge` - View full knowledge base",
        inline=False
    )
    
    embed.add_field(
        name="⚙️ Configuration",
        value="`/setaichannel` - Set AI response channel\n`/setreportchannel` - Set unanswered question report channel\n`/help` - View all commands\n`/status` - Check bot configuration",
        inline=False
    )
    
    embed.add_field(
        name="👥 Utility (Prefix)",
        value="`?member` - See total member count",
        inline=False
    )
    
    embed.add_field(
        name="💡 How It Works",
        value="1. Set your knowledge base with `/setknowledge`\n2. Set the AI channel with `/setaichannel`\n3. Optionally set a report channel with `/setreportchannel`\n4. Ask questions in the AI channel!\n\nIf a question is support-related but not in the knowledge base, the bot replies with a helpful message and reports it.",
        inline=False
    )
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="status", description="View bot configuration status")
@app_commands.checks.has_permissions(administrator=True)
async def status_slash(interaction: discord.Interaction):
    embed = discord.Embed(
        title="🔧 Bot Status",
        description="Current configuration",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    
    kb_status = "✅ Set" if knowledge_base else "❌ Not Set"
    ai_channel_status = f"✅ {bot.get_channel(ai_channel_id).mention}" if ai_channel_id and bot.get_channel(ai_channel_id) else "❌ Not Set"
    report_channel_status = f"✅ {bot.get_channel(report_channel_id).mention}" if report_channel_id and bot.get_channel(report_channel_id) else "❌ Not Set"
    gemini_status = "✅ Active" if gemini_client else "❌ Not Configured"
    
    embed.add_field(name="Knowledge Base", value=kb_status, inline=True)
    embed.add_field(name="Knowledge Base Size", value=f"{len(knowledge_base)} characters" if knowledge_base else "Empty", inline=True)
    embed.add_field(name="AI Channel", value=ai_channel_status, inline=True)
    embed.add_field(name="Report Channel", value=report_channel_status, inline=True)
    embed.add_field(name="Gemini API", value=gemini_status, inline=True)
    embed.add_field(name="Bot Status", value="✅ Online", inline=True)
    
    await interaction.response.send_message(embed=embed)

# ========== PREFIX COMMANDS ==========

@bot.command(name="member")
async def member_command(ctx):
    """Show total member count"""
    if ctx.guild:
        member_count = ctx.guild.member_count
        embed = discord.Embed(
            title="👥 Member Count",
            description=f"Total members in **{ctx.guild.name}**: **{member_count}**",
            color=discord.Color.blurple(),
            timestamp=discord.utils.utcnow()
        )
        embed.set_thumbnail(url=ctx.guild.icon.url if ctx.guild.icon else None)
        await ctx.send(embed=embed)
    else:
        await ctx.send("❌ This command can only be used in a server.")

@bot.command(name="setknowledge")
@commands.has_permissions(administrator=True)
async def setknowledge_prefix(ctx, *, text: str):
    """Set the AI knowledge base"""
    global knowledge_base
    knowledge_base = text
    save_data()
    
    embed = discord.Embed(
        title="✅ Knowledge Base Set",
        description=f"Successfully set the AI knowledge base with {len(text)} characters.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Updated by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Preview", value=text[:200] + ("..." if len(text) > 200 else ""), inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name="addknowledge")
@commands.has_permissions(administrator=True)
async def addknowledge_prefix(ctx, *, text: str):
    """Add to the AI knowledge base"""
    global knowledge_base
    knowledge_base += "\n" + text if knowledge_base else text
    save_data()
    
    embed = discord.Embed(
        title="✅ Knowledge Base Updated",
        description=f"Successfully added {len(text)} characters to the AI knowledge base.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Updated by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Added Text Preview", value=text[:200] + ("..." if len(text) > 200 else ""), inline=False)
    embed.add_field(name="Total Knowledge Base Size", value=f"{len(knowledge_base)} characters", inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name="clearknowledge")
@commands.has_permissions(administrator=True)
async def clearknowledge_prefix(ctx):
    """Clear the AI knowledge base"""
    global knowledge_base
    knowledge_base = ""
    save_data()
    
    embed = discord.Embed(
        title="✅ Knowledge Base Cleared",
        description="The AI knowledge base has been successfully cleared.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Cleared by", value=ctx.author.mention, inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name="setaichannel")
@commands.has_permissions(administrator=True)
async def setaichannel_prefix(ctx, channel: discord.TextChannel):
    """Set the channel where AI replies to messages"""
    global ai_channel_id
    ai_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ AI Channel Set",
        description=f"The AI will now reply to all messages in {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    if not knowledge_base:
        embed.add_field(name="⚠️ Warning", value="Knowledge base is empty! Use `?setknowledge` to add information before testing.", inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name="setreportchannel")
@commands.has_permissions(administrator=True)
async def setreportchannel_prefix(ctx, channel: discord.TextChannel):
    """Set the channel where unanswered questions are reported"""
    global report_channel_id
    report_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ Report Channel Set",
        description=f"Unanswered questions will now be reported to {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name="viewknowledge")
@commands.has_permissions(administrator=True)
async def viewknowledge_prefix(ctx):
    """View the complete AI knowledge base"""
    if not knowledge_base:
        embed = discord.Embed(
            title="📚 Knowledge Base",
            description="The knowledge base is currently empty.",
            color=discord.Color.orange(),
            timestamp=discord.utils.utcnow()
        )
        await ctx.send(embed=embed)
        return
    
    if len(knowledge_base) > 4096:
        embed = discord.Embed(
            title="📚 Knowledge Base (Part 1)",
            description=knowledge_base[:4096],
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Total Size", value=f"{len(knowledge_base)} characters", inline=False)
        await ctx.send(embed=embed)
        
        remaining = knowledge_base[4096:]
        while len(remaining) > 0:
            chunk = remaining[:4096]
            remaining = remaining[4096:]
            embed = discord.Embed(
                title="📚 Knowledge Base (Continued)",
                description=chunk,
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            await ctx.send(embed=embed)
    else:
        embed = discord.Embed(
            title="📚 Knowledge Base",
            description=knowledge_base,
            color=discord.Color.blue(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Total Size", value=f"{len(knowledge_base)} characters", inline=False)
        await ctx.send(embed=embed)

@bot.command(name="status")
@commands.has_permissions(administrator=True)
async def status_prefix(ctx):
    """View bot configuration status"""
    embed = discord.Embed(
        title="🔧 Bot Status",
        description="Current configuration",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    
    kb_status = "✅ Set" if knowledge_base else "❌ Not Set"
    ai_channel_status = f"✅ {bot.get_channel(ai_channel_id).mention}" if ai_channel_id and bot.get_channel(ai_channel_id) else "❌ Not Set"
    report_channel_status = f"✅ {bot.get_channel(report_channel_id).mention}" if report_channel_id and bot.get_channel(report_channel_id) else "❌ Not Set"
    gemini_status = "✅ Active" if gemini_client else "❌ Not Configured"
    
    embed.add_field(name="Knowledge Base", value=kb_status, inline=True)
    embed.add_field(name="Knowledge Base Size", value=f"{len(knowledge_base)} characters" if knowledge_base else "Empty", inline=True)
    embed.add_field(name="AI Channel", value=ai_channel_status, inline=True)
    embed.add_field(name="Report Channel", value=report_channel_status, inline=True)
    embed.add_field(name="Gemini API", value=gemini_status, inline=True)
    embed.add_field(name="Bot Status", value="✅ Online", inline=True)
    
    await ctx.send(embed=embed)

if __name__ == "__main__":
    try:
        token = os.environ.get("DISCORD_TOKEN")
        if not token:
            print("ERROR: DISCORD_TOKEN not found in environment variables.")
            print("Please add your Discord bot token to Replit Secrets with the key 'DISCORD_TOKEN'")
            exit(1)
        
        if not gemini_api_key:
            print("WARNING: GEMINI_API_KEY not found in environment variables.")
            print("The AI features will not work. Please add your Gemini API key to Replit Secrets.")
        
        load_data()
        bot.run(token)
    except Exception as e:
        print(f"Failed to start bot: {e}")
