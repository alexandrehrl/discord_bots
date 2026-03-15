# Bot discord pour afficher un leaderboard des joueurs d'un clan sur le jeu brawlhalla, en utilisant l'api privée du jeu.
import os
import discord
import requests
import asyncio
from discord.ext import tasks
from dotenv import load_dotenv

load_dotenv()
DISCORD_TOKEN = ""
BRAWLHALLA_API_KEY = ""
CLAN_ID = 0 #ID clan brawlhalla
CHANNEL_ID = 0 #ID du salon discord
PS4_PLAYERS = [] #ID des potentiels joueurs console

if not DISCORD_TOKEN or not BRAWLHALLA_API_KEY:
    raise ValueError("token discord/cle api brawl introuvable")

intents = discord.Intents.default()
intents.messages = True  
bot = discord.Client(intents=intents)
BASE_URL = "https://api.brawlhalla.com"

@bot.event
async def on_ready():
    print(f'Connecté en tant que {bot.user}')
    await clear_channel_messages()
    await send_clan_ranking()
    await bot.close()

async def clear_channel_messages():
    """supprime les messages du salon"""
    channel = bot.get_channel(CHANNEL_ID)
    if channel:
        await channel.purge()
    else:
        print("salon inexistant")

async def fetch_player_elo(player_id):
    """ peak elo d'un joueur en fonction de son id """
    url = f"{BASE_URL}/player/{player_id}/ranked?api_key={BRAWLHALLA_API_KEY}"
    for _ in range(2):  # retry
        response = requests.get(url)
        if response.status_code == 200:
            player_data = response.json()
            return player_data.get("peak_rating", 0)  # récupérer l'elo ou 0 par défaut
        await asyncio.sleep(0.5)  # pause pour éviter surcharge
    return 0  

async def send_clan_ranking():
    print("récupération données clan")
    url = f"{BASE_URL}/clan/{CLAN_ID}/?api_key={BRAWLHALLA_API_KEY}"
    response = requests.get(url)
    
    if response.status_code != 200:
        print("erreur recupération data clan")
        return
    
    clan_data = response.json()
    members = clan_data.get("clan", [])
    
    if not isinstance(members, list) or not members:
        print("Aucun membre trouvé dans le clan.")
        return
    
    # récupération des elos individuels
    player_elos = []
    for member in members:
        player_id = member.get("brawlhalla_id")
        peak_elo = await fetch_player_elo(player_id)
        if peak_elo > 0:  # Filtrer les joueurs sans elo
            player_elos.append({"name": member.get("name", "Inconnu"), "peak_rating": peak_elo})
        await asyncio.sleep(0.5)  # Pause pour éviter surcharge requêtes
    
    # Ajout des joueurs PS4
    for ps4_id in PS4_PLAYERS:
        peak_elo = await fetch_player_elo(ps4_id)
        if peak_elo > 0:
            player_elos.append({"name": f"PS4_Player_{ps4_id}", "peak_rating": peak_elo})
    
    # trier les joueurs par Peak Elo décroissant
    sorted_members = sorted(player_elos, key=lambda x: int(x["peak_rating"]), reverse=True)
    
    # diviser en groupes de 20 (Discord a une limite de caractères)
    channel = bot.get_channel(CHANNEL_ID)
    if not channel:
        print("Salon inexistant")
        return
    
    first_embed = True
    for i in range(0, len(sorted_members), 20):
        embed = discord.Embed(
            title=f"Leaderboard 1v1 {clan_data.get('clan_name', 'Inconnu')}" if first_embed else "",
            description="Classement basé sur le Peak Elo 1v1" if first_embed else "",
            color=discord.Color.blue()
        )
        first_embed = False
        
        for j, member in enumerate(sorted_members[i:i+20], i+1):
            embed.add_field(name=f"{j}. {member['name']} : {member['peak_rating']}", value="\u200b", inline=False)
        
        await channel.send(embed=embed)

# Lancer le bot
bot.run(DISCORD_TOKEN)
