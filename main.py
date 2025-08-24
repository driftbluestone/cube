import discord, random, json, time, os
import matplotlib.pyplot as plt
from pathlib import Path as path
from modules import worldgen, romanize, perlin
bot = discord.Client(
    intents=discord.Intents.all(),
    allowed_mentions=discord.AllowedMentions(
        users=False,
        everyone=False,
        roles=False,
        replied_user=True,
    ))
tree = discord.app_commands.CommandTree(bot)
DIR = path(__file__).parent.absolute()
with open(f"{DIR}/TOKEN.txt", "r") as file:
    TOKEN = file.read()

cubes = {}
fight_data = {}
action_options = ["attack", "parry", "flee"]

def load_data():
    global cubes
    for filepath in os.listdir(f"{DIR}/dynamic/inventory"):
        with open(f"{DIR}/dynamic/inventory/{filepath}", "r") as file:
            cubes[filepath[:-5]] = json.load(file)
load_data()

@bot.event
async def on_ready():
    try:
        synced = await tree.sync()
        print(f"Synced {len(synced)} commands.")
    except Exception as e:
        print(f"Error syncing commands: {e}")
    print(f'Straight up cubing it as {bot.user}!')

@bot.event
async def on_message(ctx):
    if ctx.author.bot:
        return
    user_id = str(ctx.author.id)
    try:
        if ctx.channel.id == fight_data[user_id][0].id:
            await manage_action(ctx, user_id, fight_data[user_id][0])
    except: pass

def inventory(user_id, value):
    cubes[user_id] = cubes.get(user_id, 0) + value
    with open(f"{DIR}/data/dynamic/{user_id}.json", "w") as file:
        json.dump(cubes[user_id], file)

@tree.command(name="cube", description="straight up cubing it!!")
async def cube(interaction:discord.Interaction):
    user_id = str(interaction.user.id)
    gain = random.randint(1,10)
    inventory(user_id, gain)
    embed = discord.Embed(description=f"You cubed sucessfully!\nGained {gain} cubes!\nYou now have {cubes[user_id]} cubes.")
    return await interaction.response.send_message(embed=embed)

@tree.command(name="fight",description="initiate a fight")
async def fight(interaction:discord.Interaction):
    user_id = str(interaction.user.id)
    user_health = 100
    enemy_health = 100
    await interaction.response.send_message("Fight started!")
    while user_health > 0 and enemy_health > 0:
        user_damage = random.randint(10,20)
        enemy_damage = random.randint(10,20)
        enemy_health -= user_damage
        user_health -= enemy_damage
        if enemy_health <= 0:
            break
        if user_health <= 0:
            break
        desc = f"You deal {user_damage} damage.\nThe enemy has {enemy_health} health remaining."
        time.sleep(0.5)
        await interaction.channel.send(desc)
        desc = f"The enemy deals {enemy_damage} damage.\nYou have {user_health} health remaining."
        time.sleep(0.5)
        await interaction.channel.send(desc)
    time.sleep(0.5)
    cube_change = round(random.randint(10,20)+(cubes.get(user_id, 0)*0.1))
    if user_health <= 0 and not enemy_health <= 0:
        inventory(user_id, -cube_change)
        await interaction.channel.send(f"You were defeated by the enemy!\nLost {cube_change} cubes!\nYou now have {cubes[user_id]} cubes.")
    elif enemy_health <= 0 and not user_health <= 0:
        inventory(user_id, cube_change)
        await interaction.channel.send(f"You defeated the enemy!\nGained {cube_change} cubes!\nYou now have {cubes[user_id]} cubes.")
    else:
        await interaction.channel.send(f"You both defeated each other!\nNo cubes gained.")

@tree.command(name="fightv2",description="initiate a fight but better!! (i wanted to keep the old system for fun)")
async def fightv2(interaction:discord.Interaction):
    user_id = str(interaction.user.id)
    if user_id in fight_data:
        return await interaction.response.send_message("You're already in the middle of a fight!")
    message = await interaction.response.send_message("Fight started! Go to the thread to battle.")
    message = await interaction.channel.fetch_message(message.message_id)
    thread = await message.create_thread(name=f"{interaction.user.display_name}'s battle")
    emindmg = random.randint(6,14)
    fight_data[user_id] = [thread, [100, 10, 20], [100, emindmg, emindmg+random.randint(3,8)]]
    embed = discord.Embed(title="enemy battle!!!!",description="a battle against an enemy")
    embed.add_field(name="",value=f"**<@{user_id}>**\nHealth: {fight_data[user_id][1][0]}\nDmg Range: 10-20")
    embed.add_field(name="Enemy", value=f"Health: {fight_data[user_id][2][0]}\nDmg Range: {fight_data[user_id][2][1]}-{fight_data[user_id][2][2]}")
    embed.add_field(name="test",value="test",inline=False)
    await thread.send(embed=embed)
    embed = discord.Embed(title="Action",description="What would you like to do?")
    embed.add_field(name="Actions",value="1. Attack\n2. Parry next attack\n3. Flee")
    await thread.send(embed=embed)

async def manage_action(ctx, user_id, thread):
    actions = ctx.content.split()
    try:
        action = action_options[int(actions[0])-1]
    except:
        return
    if action == "attack":
        damage = random.randint(fight_data[user_id][1][1], fight_data[user_id][2][2])
        if random.randint(1,4) == 1:
            description = f"The enemy dodges!\nDealt 0 damage."
        else:
            fight_data[user_id][2][0] -= damage
            description = f"Dealt {damage} damage.\nThe enemy has {fight_data[user_id][2][0]} HP remaining"
    if action == "parry":
        damage = round(random.randint(fight_data[user_id][2][1], fight_data[user_id][2][2])/2)
        if random.randint(1,3) == 1:
            fight_data[user_id][2][0] -= damage
            description = f"You manage to parry the attack!\nThe enemy takes {damage} damage. {fight_data[user_id][2][0]} HP remaining."
        else:
            fight_data[user_id][1][0] -= damage
            description = f"You fail to parry the attack.\nTake {damage} damage. {fight_data[user_id][1][0]} HP remaining"
    if action == "flee":
        await thread.send(embed=discord.Embed(title = "You flee the fight!"))
        fight_data.pop(user_id)
        time.sleep(1)
        return await thread.edit(archived = True)
    embed = discord.Embed(title=f"You {action}!",description=description)
    if fight_data[user_id][2][0] <= 0:
        await thread.send(embed=embed)
        await fight_over(user_id, thread, True)
    if action == "attack":
        damage = random.randint(fight_data[user_id][2][1], fight_data[user_id][2][2])
        if random.randint(1,5) == 1:
            description = "The enemy misses!\nDealt 0 damage."
        else:
            fight_data[user_id][1][0] -= damage
            description = f"The enemy deals {damage} damage.\n{fight_data[user_id][1][0]} HP remaining"
        embed.add_field(name="The Enemy attacks you!",value=description, inline = False)
    await thread.send(embed=embed)
    if fight_data[user_id][1][0] <= 0:
        await fight_over(user_id, thread, False)

async def fight_over(user_id, thread, winner):
    if winner:
        await thread.send(f"you're win!")
    if not winner:
        await thread.send(f"you're lose idot")
    fight_data.pop(user_id)
    time.sleep(1)
    return await thread.edit(archived = True)

@tree.command(name="perlin",description="perlin test")
async def gen_perlin(interaction:discord.Interaction, size:int, scale:int, octaves:int, lacunarity:float, gain:float,seed:int):
    await interaction.response.defer()
    noise = perlin.perlin(size, scale, octaves, lacunarity, gain, seed)
    m = noise.min()
    M = noise.max()
    img = (noise - m) / (M - m + 1e-12)

    # Save as a grayscale image
    plt.imsave("noise.png", img, cmap="gray")
    image = f"{DIR}/noise.png"
    await interaction.followup.send(file=discord.File(image))

@tree.command(name="worldgen",description="world generation test, only planet option is 'earth'")
async def gen_world(interaction:discord.Interaction, planet:str):
    await interaction.response.defer()
    world = worldgen.worldgen(planet)
    plt.imsave("biome_map.png", world)
    image = f"{DIR}/biome_map.png"
    await interaction.followup.send(file=discord.File(image))

@tree.command(name="reload",description="reload jsons")
async def reload(interaction:discord.Interaction):
    load_data()
    worldgen.biomeloader()
    await interaction.response.send_message("jsons reloaded")


bot.run(TOKEN)