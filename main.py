import discord
from discord import app_commands
from discord.ext import commands
from datetime import datetime
from collections import defaultdict
import json
import os

intents = discord.Intents.default()
intents.message_content = True
intents.members = True
intents.guilds = True

bot = commands.Bot(command_prefix=”/”, intents=intents)

MODERATION_ROLE_ID = 1373610802791321701
LEADERSHIP_ROLE_ID = 1352785562771263501
SESSION_LOG_CHANNELS = [1375293054302425208, 1375292635614281778]
TICKET_CHANNEL_ID = 1375325885418180688

points_data = {}
message_counts = defaultdict(int)

def load_data():
global points_data
if os.path.exists(‘points_data.json’):
with open(‘points_data.json’, ‘r’) as f:
points_data = json.load(f)
else:
points_data = {}

def save_data():
with open(‘points_data.json’, ‘w’) as f:
json.dump(points_data, f, indent=4)

def get_user_points(user_id):
user_id = str(user_id)
if user_id not in points_data:
points_data[user_id] = {‘host’: 0, ‘co_host’: 0, ‘helper’: 0, ‘moderation’: 0}
return points_data[user_id]

@bot.event
async def on_ready():
print(f’{bot.user} has connected to Discord!’)
load_data()
try:
synced = await bot.tree.sync()
print(f”Synced {len(synced)} commands”)
except Exception as e:
print(f”Failed to sync: {e}”)

def check_log_format(content):
format1 = [“Your username:”, “Your rank:”, “Co-host username:”, “Co-host rank:”, “Supervisor username:”, “Supervisor grade”, “Drill hosted:”, “Proof:”]
format2 = [“Your username:”, “Your rank:”, “Co-host username:”, “Co-host rank:”, “Supervisor username:”, “Supervisor grade”, “Helper(s) username:”, “Helper(s) rank:”, “Proof:”]
format1_valid = all(field.lower() in content.lower() for field in format1)
format2_valid = all(field.lower() in content.lower() for field in format2)
return format1_valid or format2_valid

@bot.event
async def on_message(message):
if message.author.bot:
return

```
if message.channel.id in SESSION_LOG_CHANNELS:
    if not check_log_format(message.content):
        try:
            await message.add_reaction("❌")
            await message.reply("❌ **LOG NOT COUNTED** - Incorrect format used.")
        except:
            pass

if MAIN_CHANNEL_ID != 0 and message.channel.id == MAIN_CHANNEL_ID:
    member = message.author
    if any(role.id == MODERATION_ROLE_ID for role in member.roles):
        user_id = str(member.id)
        message_counts[user_id] += 1
        if message_counts[user_id] >= 100:
            points = get_user_points(user_id)
            points['moderation'] += 1
            message_counts[user_id] = 0
            save_data()
            try:
                await member.send(f"🎉 You earned 1 moderation point! Total: {points['moderation']}")
            except:
                pass

await bot.process_commands(message)
```

@bot.tree.command(name=“check-session”, description=“Check session statistics”)
@app_commands.describe(username=“Username to search”, start_date=“DD/MM/YYYY”, end_date=“DD/MM/YYYY”)
async def check_session(interaction: discord.Interaction, username: str, start_date: str = None, end_date: str = None):
await interaction.response.defer()

```
host_count = 0
co_host_count = 0
helper_count = 0
start_dt = None
end_dt = None

if start_date:
    try:
        start_dt = datetime.strptime(start_date, "%d/%m/%Y")
    except:
        await interaction.followup.send("❌ Invalid start date. Use DD/MM/YYYY")
        return

if end_date:
    try:
        end_dt = datetime.strptime(end_date, "%d/%m/%Y")
        end_dt = end_dt.replace(hour=23, minute=59, second=59)
    except:
        await interaction.followup.send("❌ Invalid end date. Use DD/MM/YYYY")
        return

for channel_id in SESSION_LOG_CHANNELS:
    channel = bot.get_channel(channel_id)
    if not channel:
        continue
    
    try:
        async for message in channel.history(limit=500):
            if start_dt and message.created_at < start_dt:
                continue
            if end_dt and message.created_at > end_dt:
                continue
            if not check_log_format(message.content):
                continue
            
            content_lower = message.content.lower()
            username_lower = username.lower()
            
            if f"your username: {username_lower}" in content_lower or f"your username:{username_lower}" in content_lower:
                host_count += 1
            if f"co-host username: {username_lower}" in content_lower or f"co-host username:{username_lower}" in content_lower:
                co_host_count += 1
            if f"helper(s) username: {username_lower}" in content_lower or f"helper(s) username:{username_lower}" in content_lower:
                helper_count += 1
    except:
        pass

embed = discord.Embed(title=f"📊 Session Stats for {username}", color=discord.Color.blue(), timestamp=datetime.now())
embed.add_field(name="🎯 Host", value=str(host_count), inline=True)
embed.add_field(name="🤝 Co-Host", value=str(co_host_count), inline=True)
embed.add_field(name="💪 Helper", value=str(helper_count), inline=True)
embed.add_field(name="📈 Total", value=str(host_count + co_host_count + helper_count), inline=False)
await interaction.followup.send(embed=embed)
```

@bot.tree.command(name=“view-points”, description=“View points”)
@app_commands.describe(user=“User to check”)
async def view_points(interaction: discord.Interaction, user: discord.Member = None):
target_user = user if user else interaction.user
points = get_user_points(target_user.id)

```
embed = discord.Embed(title=f"🏆 Points for {target_user.display_name}", color=discord.Color.gold(), timestamp=datetime.now())
embed.add_field(name="🎯 Host", value=str(points['host']), inline=True)
embed.add_field(name="🤝 Co-Host", value=str(points['co_host']), inline=True)
embed.add_field(name="💪 Helper", value=str(points['helper']), inline=True)
embed.add_field(name="🛡️ Moderation", value=str(points['moderation']), inline=True)
total = points['host'] + points['co_host'] + points['helper'] + points['moderation']
embed.add_field(name="📊 Total", value=str(total), inline=False)
await interaction.response.send_message(embed=embed)
```

@bot.tree.command(name=“give-points”, description=“Give points (Leadership only)”)
@app_commands.describe(user=“User to give points”, point_type=“Point type”, amount=“Amount”)
@app_commands.choices(point_type=[
app_commands.Choice(name=“Host”, value=“host”),
app_commands.Choice(name=“Co-Host”, value=“co_host”),
app_commands.Choice(name=“Helper”, value=“helper”),
app_commands.Choice(name=“Moderation”, value=“moderation”)
])
async def give_points(interaction: discord.Interaction, user: discord.Member, point_type: str, amount: int):
if not any(role.id == LEADERSHIP_ROLE_ID for role in interaction.user.roles):
await interaction.response.send_message(“❌ No permission”, ephemeral=True)
return
if amount <= 0:
await interaction.response.send_message(“❌ Amount must be positive”, ephemeral=True)
return

```
points = get_user_points(user.id)
points[point_type] += amount
save_data()
point_names = {'host': 'Host', 'co_host': 'Co-Host', 'helper': 'Helper', 'moderation': 'Moderation'}
await interaction.response.send_message(f"✅ Gave {amount} {point_names[point_type]} points to {user.mention}!")
```

@bot.tree.command(name=“remove-points”, description=“Remove points (Department HC only)”)
@app_commands.describe(user=“User to remove points”, point_type=“Point type”, amount=“Amount”)
@app_commands.choices(point_type=[
app_commands.Choice(name=“Host”, value=“host”),
app_commands.Choice(name=“Co-Host”, value=“co_host”),
app_commands.Choice(name=“Helper”, value=“helper”),
app_commands.Choice(name=“Moderation”, value=“moderation”)
])
async def remove_points(interaction: discord.Interaction, user: discord.Member, point_type: str, amount: int):
if not any(role.id == LEADERSHIP_ROLE_ID for role in interaction.user.roles):
await interaction.response.send_message(“❌ No permission”, ephemeral=True)
return
if amount <= 0:
await interaction.response.send_message(“❌ Amount must be positive”, ephemeral=True)
return

```
points = get_user_points(user.id)
points[point_type] = max(0, points[point_type] - amount)
save_data()
point_names = {'host': 'Host', 'co_host': 'Co-Host', 'helper': 'Helper', 'moderation': 'Moderation'}
await interaction.response.send_message(f"✅ Removed {amount} {point_names[point_type]} points from {user.mention}!")
```

@bot.tree.command(name=“ticket-setup”, description=“Setup ticket system”)
async def ticket_setup(interaction: discord.Interaction):
if not interaction.user.guild_permissions.administrator:
await interaction.response.send_message(“❌ Need admin permissions”, ephemeral=True)
return

```
embed = discord.Embed(title="🎫 Support Tickets", description="Something happened? Open a ticket now.", color=discord.Color.blue())
view = TicketView()
await interaction.channel.send(embed=embed, view=view)
await interaction.response.send_message("✅ Ticket system setup!", ephemeral=True)
```

class TicketView(discord.ui.View):
def **init**(self):
super().**init**(timeout=None)

```
@discord.ui.select(
    placeholder="Select a ticket type...",
    options=[
        discord.SelectOption(label="Game Report", emoji="🎮", value="game_report"),
        discord.SelectOption(label="Game Appeal", emoji="⚖️", value="game_appeal"),
        discord.SelectOption(label="Discord Report", emoji="💬", value="discord_report"),
        discord.SelectOption(label="Discord Appeal", emoji="📝", value="discord_appeal"),
        discord.SelectOption(label="Department Report Member", emoji="👥", value="dept_report"),
        discord.SelectOption(label="Department Appeal Member", emoji="🔄", value="dept_appeal")
    ]
)
async def ticket_select(self, interaction: discord.Interaction, select: discord.ui.Select):
    ticket_type = select.values[0]
    guild = interaction.guild
    category = interaction.channel.category
    channel_name = f"ticket-{interaction.user.name}-{ticket_type}"
    
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(read_messages=False),
        interaction.user: discord.PermissionOverwrite(read_messages=True, send_messages=True),
        guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True)
    }
    
    try:
        ticket_channel = await guild.create_text_channel(name=channel_name, category=category, overwrites=overwrites)
        
        if ticket_type in ["game_report", "discord_report", "dept_report"]:
            format_message = "**Please use the following format:**\n\nYour username:\nYour rank:\nTheir username:\nTheir rank:\nRules broken:\nProof:"
        else:
            format_message = "**Please use the following format:**\n\nYour username:\nYour rank:\nInfraction:\nYour Appeal Message:"
        
        embed = discord.Embed(title=f"🎫 Ticket: {select.values[0].replace('_', ' ').title()}", description=format_message, color=discord.Color.green())
        await ticket_channel.send(f"{interaction.user.mention}", embed=embed)
        await interaction.response.send_message(f"✅ Ticket created: {ticket_channel.mention}", ephemeral=True)
    except Exception as e:
        await interaction.response.send_message(f"❌ Error: {e}", ephemeral=True)
```

bot.run(os.getenv(‘BOT_TOKEN’))
