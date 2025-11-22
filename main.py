import os
import discord
from discord.ext import commands
from datetime import timedelta
from typing import Optional, Union
from openai import OpenAI

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='?', intents=intents)

openai_api_key = os.environ.get("OPENAI_API_KEY")
openai_client = OpenAI(api_key=openai_api_key) if openai_api_key else None

knowledge_base = ""

@bot.event
async def on_ready():
    if bot.user:
        print(f'Bot is ready! Logged in as {bot.user.name} (ID: {bot.user.id})')
        print('------')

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

@bot.command(name='timeout')
@commands.has_permissions(moderate_members=True)
async def timeout(ctx, member: discord.Member, minutes: int, *, reason: Optional[str] = None):
    try:
        if not ctx.guild.me.guild_permissions.moderate_members:
            embed = create_error_embed("Missing Permissions", "I don't have permission to timeout members.")
            await ctx.send(embed=embed)
            return
        
        if member == ctx.author:
            embed = create_error_embed("Invalid Target", "You cannot timeout yourself.")
            await ctx.send(embed=embed)
            return
        
        if member == ctx.guild.owner:
            embed = create_error_embed("Invalid Target", "You cannot timeout the server owner.")
            await ctx.send(embed=embed)
            return
        
        if member.top_role >= ctx.author.top_role and ctx.author != ctx.guild.owner:
            embed = create_error_embed("Invalid Target", "You cannot timeout someone with a higher or equal role.")
            await ctx.send(embed=embed)
            return
        
        if member.top_role >= ctx.guild.me.top_role:
            embed = create_error_embed("Invalid Target", "I cannot timeout someone with a higher or equal role than me.")
            await ctx.send(embed=embed)
            return
        
        if minutes <= 0:
            embed = create_error_embed("Invalid Duration", "Timeout duration must be greater than 0 minutes.")
            await ctx.send(embed=embed)
            return
        
        if minutes > 40320:
            embed = create_error_embed("Invalid Duration", "Timeout duration cannot exceed 28 days (40320 minutes).")
            await ctx.send(embed=embed)
            return
        
        duration = timedelta(minutes=minutes)
        await member.timeout(duration, reason=reason)
        
        duration_text = f"{minutes} minute{'s' if minutes != 1 else ''}"
        embed = create_success_embed("User Timed Out", ctx.author, member, reason, duration_text)
        await ctx.send(embed=embed)
        
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to timeout this user.")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await ctx.send(embed=embed)

@timeout.error
async def timeout_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "You don't have permission to timeout members.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MemberNotFound):
        embed = create_error_embed("Member Not Found", "Could not find that member.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?timeout @user minutes [reason]`")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.BadArgument):
        embed = create_error_embed("Invalid Arguments", "Please provide a valid member mention and number of minutes.")
        await ctx.send(embed=embed)

@bot.command(name='untimeout')
@commands.has_permissions(moderate_members=True)
async def untimeout(ctx, member: discord.Member):
    try:
        if not ctx.guild.me.guild_permissions.moderate_members:
            embed = create_error_embed("Missing Permissions", "I don't have permission to remove timeouts.")
            await ctx.send(embed=embed)
            return
        
        if member.timed_out_until is None:
            embed = create_error_embed("Not Timed Out", "This user is not currently timed out.")
            await ctx.send(embed=embed)
            return
        
        await member.timeout(None)
        
        embed = create_success_embed("Timeout Removed", ctx.author, member, "Timeout removed")
        await ctx.send(embed=embed)
        
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to remove timeout from this user.")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await ctx.send(embed=embed)

@untimeout.error
async def untimeout_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "You don't have permission to remove timeouts.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MemberNotFound):
        embed = create_error_embed("Member Not Found", "Could not find that member.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?untimeout @user`")
        await ctx.send(embed=embed)

@bot.command(name='ban')
@commands.has_permissions(ban_members=True)
async def ban(ctx, member: discord.Member, *, reason: Optional[str] = None):
    try:
        if not ctx.guild.me.guild_permissions.ban_members:
            embed = create_error_embed("Missing Permissions", "I don't have permission to ban members.")
            await ctx.send(embed=embed)
            return
        
        if member == ctx.author:
            embed = create_error_embed("Invalid Target", "You cannot ban yourself.")
            await ctx.send(embed=embed)
            return
        
        if member == ctx.guild.owner:
            embed = create_error_embed("Invalid Target", "You cannot ban the server owner.")
            await ctx.send(embed=embed)
            return
        
        if member.top_role >= ctx.author.top_role and ctx.author != ctx.guild.owner:
            embed = create_error_embed("Invalid Target", "You cannot ban someone with a higher or equal role.")
            await ctx.send(embed=embed)
            return
        
        if member.top_role >= ctx.guild.me.top_role:
            embed = create_error_embed("Invalid Target", "I cannot ban someone with a higher or equal role than me.")
            await ctx.send(embed=embed)
            return
        
        await member.ban(reason=reason)
        
        embed = create_success_embed("User Banned", ctx.author, member, reason)
        embed.color = discord.Color.red()
        await ctx.send(embed=embed)
        
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to ban this user.")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await ctx.send(embed=embed)

@ban.error
async def ban_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "You don't have permission to ban members.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MemberNotFound):
        embed = create_error_embed("Member Not Found", "Could not find that member.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?ban @user [reason]`")
        await ctx.send(embed=embed)

@bot.command(name='kick')
@commands.has_permissions(kick_members=True)
async def kick(ctx, member: discord.Member, *, reason: Optional[str] = None):
    try:
        if not ctx.guild.me.guild_permissions.kick_members:
            embed = create_error_embed("Missing Permissions", "I don't have permission to kick members.")
            await ctx.send(embed=embed)
            return
        
        if member == ctx.author:
            embed = create_error_embed("Invalid Target", "You cannot kick yourself.")
            await ctx.send(embed=embed)
            return
        
        if member == ctx.guild.owner:
            embed = create_error_embed("Invalid Target", "You cannot kick the server owner.")
            await ctx.send(embed=embed)
            return
        
        if member.top_role >= ctx.author.top_role and ctx.author != ctx.guild.owner:
            embed = create_error_embed("Invalid Target", "You cannot kick someone with a higher or equal role.")
            await ctx.send(embed=embed)
            return
        
        if member.top_role >= ctx.guild.me.top_role:
            embed = create_error_embed("Invalid Target", "I cannot kick someone with a higher or equal role than me.")
            await ctx.send(embed=embed)
            return
        
        await member.kick(reason=reason)
        
        embed = create_success_embed("User Kicked", ctx.author, member, reason)
        embed.color = discord.Color.orange()
        await ctx.send(embed=embed)
        
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to kick this user.")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await ctx.send(embed=embed)

@kick.error
async def kick_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "You don't have permission to kick members.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MemberNotFound):
        embed = create_error_embed("Member Not Found", "Could not find that member.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?kick @user [reason]`")
        await ctx.send(embed=embed)

@bot.command(name='unban')
@commands.has_permissions(ban_members=True)
async def unban(ctx, *, username: str):
    try:
        if not ctx.guild.me.guild_permissions.ban_members:
            embed = create_error_embed("Missing Permissions", "I don't have permission to unban members.")
            await ctx.send(embed=embed)
            return
        
        banned_users = [entry async for entry in ctx.guild.bans()]
        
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
                    await ctx.guild.unban(user)
                    target_user = user
                    unbanned = True
                    break
            else:
                if user.name == member_name or str(user) == username:
                    await ctx.guild.unban(user)
                    target_user = user
                    unbanned = True
                    break
        
        if unbanned and target_user:
            embed = create_success_embed("User Unbanned", ctx.author, target_user, "Ban removed")
            await ctx.send(embed=embed)
        else:
            embed = create_error_embed("User Not Found", f"Could not find a banned user matching `{username}`")
            await ctx.send(embed=embed)
        
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to unban users.")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await ctx.send(embed=embed)

@unban.error
async def unban_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "You don't have permission to unban members.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?unban username#0000` or `?unban username`")
        await ctx.send(embed=embed)

@bot.command(name='purge')
@commands.has_permissions(manage_messages=True)
async def purge(ctx, amount: int):
    try:
        if not ctx.guild.me.guild_permissions.manage_messages:
            embed = create_error_embed("Missing Permissions", "I don't have permission to delete messages.")
            await ctx.send(embed=embed)
            return
        
        if amount <= 0:
            embed = create_error_embed("Invalid Amount", "Please provide a positive number of messages to delete.")
            await ctx.send(embed=embed)
            return
        
        if amount > 100:
            embed = create_error_embed("Invalid Amount", "You can only delete up to 100 messages at once.")
            await ctx.send(embed=embed)
            return
        
        deleted = await ctx.channel.purge(limit=amount + 1)
        
        embed = discord.Embed(
            title="✅ Messages Purged",
            color=discord.Color.green(),
            timestamp=discord.utils.utcnow()
        )
        embed.add_field(name="Moderator", value=ctx.author.mention, inline=True)
        embed.add_field(name="Target", value=ctx.channel.mention, inline=True)
        embed.add_field(name="Messages Deleted", value=str(len(deleted) - 1), inline=True)
        embed.add_field(name="Reason", value="Message cleanup", inline=False)
        
        msg = await ctx.send(embed=embed)
        await msg.delete(delay=5)
        
    except discord.Forbidden:
        embed = create_error_embed("Permission Error", "I don't have permission to delete messages in this channel.")
        await ctx.send(embed=embed)
    except Exception as e:
        embed = create_error_embed("Error", f"An error occurred: {str(e)}")
        await ctx.send(embed=embed)

@purge.error
async def purge_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "You don't have permission to manage messages.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?purge <amount>`")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.BadArgument):
        embed = create_error_embed("Invalid Arguments", "Please provide a valid number of messages to delete.")
        await ctx.send(embed=embed)

@bot.command(name='setknowledge')
@commands.has_permissions(administrator=True)
async def setknowledge(ctx, *, text: str):
    global knowledge_base
    knowledge_base = text
    
    embed = discord.Embed(
        title="✅ Knowledge Base Updated",
        description=f"Successfully updated the AI knowledge base with {len(text)} characters.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Updated by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Preview", value=text[:200] + ("..." if len(text) > 200 else ""), inline=False)
    
    await ctx.send(embed=embed)

@setknowledge.error
async def setknowledge_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "Only administrators can update the knowledge base.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?setknowledge <text>`\nExample: `?setknowledge Our server is about gaming and we have weekly tournaments.`")
        await ctx.send(embed=embed)

@bot.command(name='addknowledge')
@commands.has_permissions(administrator=True)
async def addknowledge(ctx, *, text: str):
    global knowledge_base
    knowledge_base += "\n" + text if knowledge_base else text
    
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

@addknowledge.error
async def addknowledge_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "Only administrators can add to the knowledge base.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?addknowledge <text>`\nExample: `?addknowledge We also play Counter-Strike 2.`")
        await ctx.send(embed=embed)

@bot.command(name='clearknowledge')
@commands.has_permissions(administrator=True)
async def clearknowledge(ctx):
    global knowledge_base
    knowledge_base = ""
    
    embed = discord.Embed(
        title="✅ Knowledge Base Cleared",
        description="The AI knowledge base has been successfully cleared.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Cleared by", value=ctx.author.mention, inline=False)
    
    await ctx.send(embed=embed)

@clearknowledge.error
async def clearknowledge_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "Only administrators can clear the knowledge base.")
        await ctx.send(embed=embed)

@bot.command(name='ask')
async def ask(ctx, *, question: str):
    global knowledge_base
    
    if not openai_client:
        embed = create_error_embed("AI Not Configured", "The OpenAI API key hasn't been configured. Please contact an administrator to set up the OPENAI_API_KEY in Replit Secrets.")
        await ctx.send(embed=embed)
        return
    
    if not knowledge_base:
        embed = create_error_embed("No Knowledge Base", "The knowledge base hasn't been set yet. An administrator needs to use `?setknowledge <text>` first.")
        await ctx.send(embed=embed)
        return
    
    try:
        async with ctx.typing():
            def get_ai_response():
                return openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=[
                        {
                            "role": "system",
                            "content": f"You are a helpful assistant answering questions based on the following information:\n\n{knowledge_base}\n\nOnly answer questions based on this information. If the question cannot be answered from this information, politely say you don't have that information in your knowledge base."
                        },
                        {
                            "role": "user",
                            "content": question
                        }
                    ],
                    max_tokens=500
                )
            
            response = await bot.loop.run_in_executor(None, get_ai_response)
            answer = response.choices[0].message.content
            
            embed = discord.Embed(
                title="🤖 AI Answer",
                color=discord.Color.blue(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Question", value=question, inline=False)
            embed.add_field(name="Answer", value=answer, inline=False)
            embed.set_footer(text=f"Asked by {ctx.author.display_name}", icon_url=ctx.author.display_avatar.url)
            
            await ctx.send(embed=embed)
    
    except Exception as e:
        error_message = "An error occurred while processing your request. Please try again later or contact an administrator."
        if "authentication" in str(e).lower() or "api key" in str(e).lower():
            error_message = "The OpenAI API key is invalid or missing. Please contact an administrator."
        embed = create_error_embed("AI Error", error_message)
        await ctx.send(embed=embed)

@ask.error
async def ask_error(ctx, error):
    if isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?ask <your question>`\nExample: `?ask What are the server rules?`")
        await ctx.send(embed=embed)

if __name__ == "__main__":
    try:
        token = os.environ.get("DISCORD_TOKEN")
        if not token:
            print("ERROR: DISCORD_TOKEN not found in environment variables.")
            print("Please add your Discord bot token to Replit Secrets with the key 'DISCORD_TOKEN'")
            exit(1)
        
        bot.run(token)
    except Exception as e:
        print(f"Failed to start bot: {e}")
