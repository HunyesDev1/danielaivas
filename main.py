import os
import json
import discord
from discord.ext import commands
from discord import app_commands
from datetime import timedelta
from typing import Optional, Union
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

@bot.event
async def on_message(message):
    global ai_channel_id, knowledge_base, report_channel_id
    
    if message.author == bot.user:
        return
    
    if ai_channel_id and message.channel.id == ai_channel_id and knowledge_base:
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
                    await message.reply("⚠️ AI is not configured. Please set up the GEMINI_API_KEY.", mention_author=False)
                    return
                
                response = await bot.loop.run_in_executor(None, get_ai_response)
                
                if response is None:
                    return
                
                answer = response.text
                
                if "NOT_IN_KB" in answer:
                    await message.reply("Not according to my knowledge, no. 🤷", mention_author=False)
                    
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

def create_error_embed(title: str, description: str) -> discord.Embed:
    embed = discord.Embed(
        title=f"❌ {title}",
        description=description,
        color=discord.Color.red()
    )
    return embed

def create_success_embed(action: str, moderator: discord.Member, target: Union[discord.User, discord.Member], reason: Optional[str] = None, duration: Optional[str] = None) -> discord.Embed:
    embed = discord.Embed(
        title=f"✅ {action}",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Moderator", value=moderator.mention, inline=True)
    embed.add_field(name="Target", value=target.mention if isinstance(target, discord.Member) else str(target), inline=True)
    
    if duration:
        embed.add_field(name="Duration", value=duration, inline=True)
    
    if reason:
        embed.add_field(name="Reason", value=reason, inline=False)
    else:
        embed.add_field(name="Reason", value="No reason provided", inline=False)
    
    return embed

@bot.tree.command(name="timeout", description="Timeout a member")
@app_commands.checks.has_permissions(moderate_members=True)
async def timeout_slash(interaction: discord.Interaction, member: discord.Member, minutes: int, reason: Optional[str] = None):
    if not interaction.guild.me.guild_permissions.moderate_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to timeout members.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member == interaction.user:
        embed = create_error_embed("Invalid Target", "You cannot timeout yourself.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member == interaction.guild.owner:
        embed = create_error_embed("Invalid Target", "You cannot timeout the server owner.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.top_role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
        embed = create_error_embed("Invalid Target", "You cannot timeout someone with a higher or equal role.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.top_role >= interaction.guild.me.top_role:
        embed = create_error_embed("Invalid Target", "I cannot timeout someone with a higher or equal role than me.")
        await interaction.response.send_message(embed=embed)
        return
    
    if minutes <= 0:
        embed = create_error_embed("Invalid Duration", "Timeout duration must be greater than 0 minutes.")
        await interaction.response.send_message(embed=embed)
        return
    
    if minutes > 40320:
        embed = create_error_embed("Invalid Duration", "Timeout duration cannot exceed 28 days (40320 minutes).")
        await interaction.response.send_message(embed=embed)
        return
    
    try:
        duration = timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)
        
        duration_text = f"{minutes} minute{'s' if minutes != 1 else ''}"
        embed = create_success_embed("User Timed Out", interaction.user, member, reason, duration_text)
        await interaction.response.send_message(embed=embed)
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to timeout this user.")
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="untimeout", description="Remove timeout from a member")
@app_commands.checks.has_permissions(moderate_members=True)
async def untimeout_slash(interaction: discord.Interaction, member: discord.Member):
    if not interaction.guild.me.guild_permissions.moderate_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to remove timeouts.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.timed_out_until is None:
        embed = create_error_embed("Not Timed Out", "This user is not currently timed out.")
        await interaction.response.send_message(embed=embed)
        return
    
    try:
        await member.timeout(None)
        
        embed = create_success_embed("Timeout Removed", interaction.user, member, "Timeout removed")
        await interaction.response.send_message(embed=embed)
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to remove timeout from this user.")
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="ban", description="Ban a member")
@app_commands.checks.has_permissions(ban_members=True)
async def ban_slash(interaction: discord.Interaction, member: discord.Member, reason: Optional[str] = None):
    if not interaction.guild.me.guild_permissions.ban_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to ban members.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member == interaction.user:
        embed = create_error_embed("Invalid Target", "You cannot ban yourself.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member == interaction.guild.owner:
        embed = create_error_embed("Invalid Target", "You cannot ban the server owner.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.top_role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
        embed = create_error_embed("Invalid Target", "You cannot ban someone with a higher or equal role.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.top_role >= interaction.guild.me.top_role:
        embed = create_error_embed("Invalid Target", "I cannot ban someone with a higher or equal role than me.")
        await interaction.response.send_message(embed=embed)
        return
    
    try:
        await member.ban(reason=reason)
        
        embed = create_success_embed("User Banned", interaction.user, member, reason)
        embed.color = discord.Color.red()
        await interaction.response.send_message(embed=embed)
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to ban this user.")
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="kick", description="Kick a member")
@app_commands.checks.has_permissions(kick_members=True)
async def kick_slash(interaction: discord.Interaction, member: discord.Member, reason: Optional[str] = None):
    if not interaction.guild.me.guild_permissions.kick_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to kick members.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member == interaction.user:
        embed = create_error_embed("Invalid Target", "You cannot kick yourself.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member == interaction.guild.owner:
        embed = create_error_embed("Invalid Target", "You cannot kick the server owner.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.top_role >= interaction.user.top_role and interaction.user != interaction.guild.owner:
        embed = create_error_embed("Invalid Target", "You cannot kick someone with a higher or equal role.")
        await interaction.response.send_message(embed=embed)
        return
    
    if member.top_role >= interaction.guild.me.top_role:
        embed = create_error_embed("Invalid Target", "I cannot kick someone with a higher or equal role than me.")
        await interaction.response.send_message(embed=embed)
        return
    
    try:
        await member.kick(reason=reason)
        
        embed = create_success_embed("User Kicked", interaction.user, member, reason)
        embed.color = discord.Color.orange()
        await interaction.response.send_message(embed=embed)
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to kick this user.")
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="unban", description="Unban a user")
@app_commands.checks.has_permissions(ban_members=True)
async def unban_slash(interaction: discord.Interaction, username: str):
    if not interaction.guild.me.guild_permissions.ban_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to unban members.")
        await interaction.response.send_message(embed=embed)
        return
    
    try:
        banned_users = [entry async for entry in interaction.guild.bans()]
        
        member_name = username
        member_discriminator = None
        
        if '#' in username:
            member_name, member_discriminator = username.split('#')
        
        unbanned = False
        target_user = None
        
        for ban_entry in banned_users:
            user = ban_entry.user
            
            if member_discriminator:
                if user.name == member_name and user.discriminator == member_discriminator:
                    await interaction.guild.unban(user)
                    target_user = user
                    unbanned = True
                    break
            else:
                if user.name == member_name or str(user) == username:
                    await interaction.guild.unban(user)
                    target_user = user
                    unbanned = True
                    break
        
        if unbanned and target_user:
            embed = create_success_embed("User Unbanned", interaction.user, target_user, "Ban removed")
            await interaction.response.send_message(embed=embed)
        else:
            embed = create_error_embed("User Not Found", f"Could not find a banned user matching `{username}`")
            await interaction.response.send_message(embed=embed)
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to unban users.")
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await interaction.response.send_message(embed=embed)

@bot.tree.command(name="purge", description="Delete messages")
@app_commands.checks.has_permissions(manage_messages=True)
async def purge_slash(interaction: discord.Interaction, amount: int):
    if not interaction.guild.me.guild_permissions.manage_messages:
        embed = create_error_embed("Missing Permissions", "I don't have permission to delete messages.")
        await interaction.response.send_message(embed=embed)
        return
    
    if amount <= 0:
        embed = create_error_embed("Invalid Amount", "Please provide a positive number of messages to delete.")
        await interaction.response.send_message(embed=embed)
        return
    
    if amount > 100:
        embed = create_error_embed("Invalid Amount", "You can only delete up to 100 messages at once.")
        await interaction.response.send_message(embed=embed)
        return
    
    try:
        deleted = await interaction.channel.purge(limit=amount + 1)
        
        embed = discord.Embed(
            title="✅ Messages Purged",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Moderator", value=interaction.user.mention, inline=True)
        embed.add_field(name="Target", value=interaction.channel.mention, inline=True)
        embed.add_field(name="Messages Deleted", value=str(len(deleted) - 1), inline=True)
        embed.add_field(name="Reason", value="Message cleanup", inline=False)
        
        await interaction.response.send_message(embed=embed, delete_after=5)
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to delete messages in this channel.")
        await interaction.response.send_message(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await interaction.response.send_message(embed=embed)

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
        name="📋 Moderation Commands",
        value="`/timeout` - Timeout a member\n`/untimeout` - Remove timeout\n`/ban` - Ban a member\n`/kick` - Kick a member\n`/unban` - Unban a user\n`/purge` - Delete messages",
        inline=False
    )
    
    embed.add_field(
        name="🧠 AI & Knowledge Base",
        value="`/setknowledge` - Set the knowledge base\n`/addknowledge` - Add to knowledge base\n`/clearknowledge` - Clear knowledge base\n`/viewknowledge` - View full knowledge base",
        inline=False
    )
    
    embed.add_field(
        name="⚙️ Configuration",
        value="`/setaichannel` - Set AI response channel\n`/setreportchannel` - Set unanswered question report channel\n`/help` - View all commands",
        inline=False
    )
    
    embed.add_field(
        name="💡 How It Works",
        value="1. Set your knowledge base with `/setknowledge`\n2. Set the AI channel with `/setaichannel`\n3. Optionally set a report channel with `/setreportchannel`\n4. Ask questions in the AI channel!\n\nIf a question isn't answered, the bot replies 'Not according to my knowledge, no.' and reports it.",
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
