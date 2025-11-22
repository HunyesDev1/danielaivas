import os
import json
import re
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
general_channel_id = None
greeted_users = {}

DOWNLOAD_LINK = "https://www.meta.com/en-gb/experiences/monkey-buddys/5282789891825317/?srsltid=AfmBOortkDhAGp6DnzSazrAy9dxur1UNIwgFlcUS0v_IWoNTS8cvwjgf"
DANIEL_GREETING = (
    "Hello! I'm **Daniel the AI** 👋\n\n"
    "I'm here to help you with any issues you have with **Monkey Buddys**. "
    "Feel free to ask me about:\n"
    "• How to download or install the game\n"
    "• Technical issues or bugs\n"
    "• Gameplay questions and guides\n\n"
    "Just ask away, and I'll do my best to help! 🎮"
)

def load_data():
    global knowledge_base, ai_channel_id, report_channel_id, general_channel_id, greeted_users
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
                knowledge_base = data.get("knowledge_base", "")
                ai_channel_id = data.get("ai_channel_id", None)
                report_channel_id = data.get("report_channel_id", None)
                general_channel_id = data.get("general_channel_id", None)
                greeted_users = data.get("greeted_users", {})
        except:
            greeted_users = {}

def save_data():
    with open(DATA_FILE, 'w') as f:
        json.dump({
            "knowledge_base": knowledge_base,
            "ai_channel_id": ai_channel_id,
            "report_channel_id": report_channel_id,
            "general_channel_id": general_channel_id,
            "greeted_users": greeted_users
        }, f)

def has_links(text):
    """Check if text contains URLs"""
    url_pattern = r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+'
    return bool(re.search(url_pattern, text))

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

@bot.event
async def on_message(message):
    global ai_channel_id, knowledge_base, report_channel_id, general_channel_id, greeted_users
    
    if message.author == bot.user:
        return
    
    if ai_channel_id and message.channel.id == ai_channel_id:
        if has_links(message.content):
            response_text = "🔗 Links aren't allowed here! "
            if report_channel_id:
                report_channel = bot.get_channel(report_channel_id)
                if report_channel:
                    response_text += f"If you have a problem or something to share, please make a report in {report_channel.mention}."
                else:
                    response_text += "Please contact support if you have an issue."
            else:
                response_text += "Please contact support if you have an issue."
            await message.reply(response_text, mention_author=False)
            return
        
        server_id = str(message.guild.id)
        user_id = str(message.author.id)
        
        if server_id not in greeted_users:
            greeted_users[server_id] = []
        
        if user_id not in greeted_users[server_id]:
            greeted_users[server_id].append(user_id)
            save_data()
            
            greeting_embed = discord.Embed(
                title="Welcome! 👋",
                description=DANIEL_GREETING,
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            greeting_embed.set_footer(text="I'm here to help!")
            try:
                await message.reply(embed=greeting_embed, mention_author=False)
            except Exception as e:
                print(f"Error sending greeting: {e}")
            return
    
    if ai_channel_id and message.channel.id == ai_channel_id and knowledge_base:
        async with message.channel.typing():
            def detect_message_type():
                try:
                    response = gemini_client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=f"Classify this message into ONE of these categories. Respond with ONLY the category name:\n\n1. DOWNLOAD - asking how to download, get, or install the game\n2. BUG - reporting a technical issue, bug, or crash\n3. GAMEPLAY - asking about gameplay, features, how-to, guides\n4. CASUAL - casual chat, unrelated to game support\n\nMessage: {message.content}"
                    )
                    return response.text.strip().upper()
                except Exception as e:
                    print(f"Error detecting message type: {e}")
                    return "UNKNOWN"
            
            def get_ai_response():
                try:
                    return gemini_client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=f"You are a helpful assistant. Answer questions based on this information:\n\n{knowledge_base}\n\nIf the user's question cannot be answered from this information, respond with 'NOT_IN_KB'.\n\nUser question: {message.content}"
                    )
                except Exception as e:
                    print(f"Error in AI response: {e}")
                    return None
            
            try:
                if not gemini_client:
                    await message.reply("⚠️ AI is not configured.", mention_author=False)
                    return
                
                message_type = await bot.loop.run_in_executor(None, detect_message_type)
                
                if message_type == "DOWNLOAD":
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
                
                elif message_type == "BUG":
                    response_text = "We're sorry you're experiencing an issue! "
                    if report_channel_id:
                        report_channel = bot.get_channel(report_channel_id)
                        if report_channel:
                            response_text += f"Please make a detailed report in {report_channel.mention} and our support team will help you as soon as possible."
                        else:
                            response_text += "Please contact our support team for assistance."
                    else:
                        response_text += "Please contact our support team for assistance."
                    await message.reply(response_text, mention_author=False)
                
                elif message_type == "GAMEPLAY":
                    response = await bot.loop.run_in_executor(None, get_ai_response)
                    
                    if response is None:
                        await message.reply("❌ Error generating response", mention_author=False)
                        return
                    
                    answer = response.text
                    
                    if "NOT_IN_KB" in answer:
                        response_text = "I'm not sure about that one! 🤔 "
                        if report_channel_id:
                            report_channel = bot.get_channel(report_channel_id)
                            if report_channel:
                                response_text += f"Please ask in {report_channel.mention} and our support team will help!"
                            else:
                                response_text += "Feel free to ask something else!"
                        else:
                            response_text += "Feel free to ask something else!"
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
                
                elif message_type == "CASUAL":
                    response_text = "Hey! This channel is for support questions. "
                    if general_channel_id:
                        general_channel = bot.get_channel(general_channel_id)
                        if general_channel:
                            response_text += f"Please take your conversation to {general_channel.mention}!"
                        else:
                            response_text += "Please use a different channel for casual chat!"
                    else:
                        response_text += "Please use a different channel for casual chat!"
                    await message.reply(response_text, mention_author=False)
                
            except Exception as e:
                print(f"Error in on_message: {e}")
                await message.reply(f"❌ Error: {str(e)}", mention_author=False)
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

@bot.tree.command(name="setup", description="Complete bot setup - set all channels at once")
@app_commands.checks.has_permissions(administrator=True)
async def setup_slash(interaction: discord.Interaction, ai_channel: discord.TextChannel, report_channel: discord.TextChannel, general_channel: discord.TextChannel):
    global ai_channel_id, report_channel_id, general_channel_id
    ai_channel_id = ai_channel.id
    report_channel_id = report_channel.id
    general_channel_id = general_channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ Bot Setup Complete!",
        description="All channels have been configured successfully.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="🤖 AI Channel", value=ai_channel.mention, inline=False)
    embed.add_field(name="🐛 Report Channel", value=report_channel.mention, inline=False)
    embed.add_field(name="💬 General Channel", value=general_channel.mention, inline=False)
    embed.add_field(name="Setup by", value=interaction.user.mention, inline=False)
    embed.add_field(name="⚠️ Next Step", value="Use `/setknowledge` to add your game information, then you're ready to go!", inline=False)
    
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

@bot.tree.command(name="setreportchannel", description="Set the channel for bug reports")
@app_commands.checks.has_permissions(administrator=True)
async def setreportchannel_slash(interaction: discord.Interaction, channel: discord.TextChannel):
    global report_channel_id
    report_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ Report Channel Set",
        description=f"Bug reports and unanswered questions will be posted to {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=interaction.user.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="setgeneralchannel", description="Set the channel for general chat")
@app_commands.checks.has_permissions(administrator=True)
async def setgeneralchannel_slash(interaction: discord.Interaction, channel: discord.TextChannel):
    global general_channel_id
    general_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ General Channel Set",
        description=f"Users will be directed to {channel.mention} for casual chat.",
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
    general_channel_status = f"✅ {bot.get_channel(general_channel_id).mention}" if general_channel_id and bot.get_channel(general_channel_id) else "❌ Not Set"
    gemini_status = "✅ Active" if gemini_client else "❌ Not Configured"
    
    embed.add_field(name="Knowledge Base", value=kb_status, inline=True)
    embed.add_field(name="Knowledge Base Size", value=f"{len(knowledge_base)} characters" if knowledge_base else "Empty", inline=True)
    embed.add_field(name="AI Channel", value=ai_channel_status, inline=True)
    embed.add_field(name="Report Channel", value=report_channel_status, inline=True)
    embed.add_field(name="General Channel", value=general_channel_status, inline=True)
    embed.add_field(name="Gemini API", value=gemini_status, inline=True)
    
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
    """Set the channel for bug reports"""
    global report_channel_id
    report_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ Report Channel Set",
        description=f"Bug reports and unanswered questions will be posted to {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name="setgeneralchannel")
@commands.has_permissions(administrator=True)
async def setgeneralchannel_prefix(ctx, channel: discord.TextChannel):
    """Set the channel for general chat"""
    global general_channel_id
    general_channel_id = channel.id
    save_data()
    
    embed = discord.Embed(
        title="✅ General Channel Set",
        description=f"Users will be directed to {channel.mention} for casual chat.",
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
    general_channel_status = f"✅ {bot.get_channel(general_channel_id).mention}" if general_channel_id and bot.get_channel(general_channel_id) else "❌ Not Set"
    gemini_status = "✅ Active" if gemini_client else "❌ Not Configured"
    
    kb_size = f"{len(knowledge_base)} characters" if knowledge_base else "Empty"
    
    embed.add_field(name="Knowledge Base", value=kb_status, inline=True)
    embed.add_field(name="KB Size", value=kb_size, inline=True)
    embed.add_field(name="AI Channel", value=ai_channel_status, inline=True)
    embed.add_field(name="Report Channel", value=report_channel_status, inline=True)
    embed.add_field(name="General Channel", value=general_channel_status, inline=True)
    embed.add_field(name="Gemini API", value=gemini_status, inline=True)
    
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
