import os
import discord
from discord.ext import commands
from datetime import timedelta
from typing import Optional, Union
from google import genai

intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='?', intents=intents)

gemini_api_key = os.environ.get("GEMINI_API_KEY")
gemini_client = genai.Client(api_key=gemini_api_key) if gemini_api_key else None

knowledge_base = """Monkey Buddys VR features four main gamemodes: Casual, Rising Liquid, Infection, and Freeze Tag. Players can enjoy different challenges depending on which gamemode they choose.

The game offers a variety of paid items in USD. Mod Menu V1 costs $9.99 and includes platforms, moon gravity, rainbow monkey, speed boost, and the car monkey. Mod Menu V2 costs $14.99 and adds sticky and cloud platforms, ragdoll physics, and push hands to the same features as V1. The Golden Menu, priced at $9.99, allows players to spawn gold, spawn gems, use a money gun, and turn themselves golden. Individual items include Spider Monkey for $9.99 which gives a webslinging ability, Jetpack and Grappler for $4.99 each, Size Changer for $14.99, and Push and Ragdoll for $4.99. Additionally, the Dark Matter Bundle costs $7.99 and includes a dark matter cape, mask, and crown.

Currently, the game has two maps: Forest and Mall. Players spawn in the Cabin located in the Forest. To reach the Mall, exit the cabin and follow the path to the right until you see a sign for the Mall. Inside the Mall, there are two stores: Luxury Prime, where players can purchase paid items, and Thrift Fits, where players can get cosmetics. There is also a Wardrobe located inside the mall, where players can change and equip their purchased items. If you continue further inside past Luxury Prime and up the stairs, there is an entryway that leads to the Pool Room.

Players can earn in-game money through a job called "The Dump," located in the Mall. To start the job, click the Start Job button on the screen inside The Dump. There are seven trashcans across the Mall and Forest — five in the Mall and two in the Forest. Players must collect nearby trash and place it into the trashcans to receive trashbags. Each trashbag delivered to the dumpster at The Dump earns 50 cash. Completing all seven bags within the eight-minute time limit gives an additional 100 bonus, for a total of 450 cash.

Joining lobbies depends on whether it is the player's first time playing. First-time players spawn at the tutorial, where following the path and jumping down will automatically place them into a public lobby. Returning players spawn in the Cabin, and going downstairs and exiting the cabin will automatically join them into a public lobby. Players can also join private lobbies by going downstairs to the board, choosing a gamemode, and entering a custom lobby code.

The Board is located downstairs in the Cabin and contains multiple tabs. The Lobby tab has two sections: Lobby Data, which shows room code and player count, and Create/Join, which lets players join codes and switch gamemodes. The Customizations tab allows players to change their color and face, although usernames are tied to the player's Meta account and cannot be changed. The Friends tab lets players view added friends, join them, and add new friends by holding a fist bump for five seconds. The Promo tab is where players can redeem promo codes for rewards, with codes typically announced in the Discord server. Lastly, the Settings tab offers options for smooth turn, snap turn, and adjusting graphics performance."""
ai_channel_id = None

@bot.event
async def on_ready():
    if bot.user:
        print(f'Bot is ready! Logged in as {bot.user.name} (ID: {bot.user.id})')
        print('------')

@bot.event
async def on_message(message):
    global ai_channel_id, knowledge_base
    
    if message.author == bot.user:
        return
    
    if not message.content.startswith('?'):
        if ai_channel_id and message.channel.id == ai_channel_id and knowledge_base:
            async with message.channel.typing():
                def get_ai_response():
                    return gemini_client.models.generate_content(
                        model="gemini-2.5-flash",
                        contents=f"You are a helpful assistant. Answer questions based on this information:\n\n{knowledge_base}\n\nIf the user's question cannot be answered from this information, respond with 'I don't have that information.'\n\nUser question: {message.content}"
                    )
                
                try:
                    response = await bot.loop.run_in_executor(None, get_ai_response)
                    answer = response.text
                    
                    if "i don't have that information" not in answer.lower():
                        await message.reply(answer, mention_author=False)
                except Exception as e:
                    pass
    
    await bot.process_commands(message)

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
    
    try:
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
    if not ctx.guild.me.guild_permissions.moderate_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to remove timeouts.")
        await ctx.send(embed=embed)
        return
    
    if member.timed_out_until is None:
        embed = create_error_embed("Not Timed Out", "This user is not currently timed out.")
        await ctx.send(embed=embed)
        return
    
    try:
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
    
    try:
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
    
    try:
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
    if not ctx.guild.me.guild_permissions.ban_members:
        embed = create_error_embed("Missing Permissions", "I don't have permission to unban members.")
        await ctx.send(embed=embed)
        return
    
    try:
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
    
    try:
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

@bot.command(name='setaichannel')
@commands.has_permissions(administrator=True)
async def setaichannel(ctx, channel: discord.TextChannel):
    global ai_channel_id
    ai_channel_id = channel.id
    
    embed = discord.Embed(
        title="✅ AI Channel Set",
        description=f"The AI will now reply to all messages in {channel.mention}.",
        color=discord.Color.green(),
        timestamp=discord.utils.utcnow()
    )
    embed.add_field(name="Set by", value=ctx.author.mention, inline=False)
    embed.add_field(name="Channel", value=channel.mention, inline=False)
    
    await ctx.send(embed=embed)

@setaichannel.error
async def setaichannel_error(ctx, error):
    if isinstance(error, commands.MissingPermissions):
        embed = create_error_embed("Missing Permissions", "Only administrators can set the AI channel.")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.MissingRequiredArgument):
        embed = create_error_embed("Missing Arguments", "Usage: `?setaichannel #channel`")
        await ctx.send(embed=embed)
    elif isinstance(error, commands.BadArgument):
        embed = create_error_embed("Invalid Arguments", "Please mention a valid channel.")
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
