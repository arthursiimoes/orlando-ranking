import discord
from discord.ext import commands
from collections import defaultdict
import json
import os

# ---- CONFIGURAÇÕES ----
TOKEN = ""
CANAL_ID = 1412261758629970041 # Canal onde será processado o histórico
ARQUIVO_RANKING = "ranking.json"

# ---- INTENTS ----
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
bot = commands.Bot(command_prefix="!", intents=intents, case_insensitive=True)

mention_count = defaultdict(int)       # Quantas vezes cada usuário foi mencionado
mention_authors = defaultdict(set)     # Quem já mencionou quem (controle único)

# ---- FUNÇÕES DE PERSISTÊNCIA ----
def carregar_ranking():
    global mention_count, mention_authors
    if os.path.exists(ARQUIVO_RANKING):
        with open(ARQUIVO_RANKING, "r", encoding="utf-8") as f:
            data = json.load(f)
            mention_count = defaultdict(int, {int(k): v for k, v in data["counts"].items()})
            mention_authors = defaultdict(set, {int(k): set(v) for k, v in data["authors"].items()})
    else:
        mention_count = defaultdict(int)
        mention_authors = defaultdict(set)

def salvar_ranking():
    with open(ARQUIVO_RANKING, "w", encoding="utf-8") as f:
        data = {
            "counts": dict(mention_count),
            "authors": {k: list(v) for k, v in mention_authors.items()}
        }
        json.dump(data, f, ensure_ascii=False, indent=4)

# ---- AJUSTE DE PLURAL ----
def plural(mencoes):
    return "menção" if mencoes == 1 else "menções"

# ---- FUNÇÃO PARA CRIAR EMBED ----
async def criar_embed(usuario=None):
    if not mention_count:
        embed = discord.Embed(
            title="🏆 RANKING DE MENÇÕES",
            description="Ainda não há menções registradas.",
            color=discord.Color.gold()
        )
        embed.set_footer(text="💡 Use !rank para ver o ranking geral e !rank @usuario para estatísticas individuais.")
        return embed

    ranking_ordenado = sorted(mention_count.items(), key=lambda x: x[1], reverse=True)
    top10 = ranking_ordenado[:10]
    max_mentions = ranking_ordenado[0][1] if ranking_ordenado else 0

    embed = discord.Embed(title="🏆 RANKING DE MENÇÕES", color=discord.Color.gold())

    if usuario is None:
        # Ranking geral
        ranking_texto = ""
        for i, (user_id, count) in enumerate(top10, start=1):
            user = bot.get_user(user_id)
            if user is None:
                try:
                    user = await bot.fetch_user(user_id)
                except:
                    continue
            if i == 1:
                medal = "🏅"
            elif i == 2:
                medal = "🥈"
            elif i == 3:
                medal = "🥉"
            else:
                medal = f"{i}º"
            ranking_texto += f"{medal} {user.mention} | 🔔 {count} {plural(count)}\n"
        embed.add_field(name="TOP 10:\n\n", value=ranking_texto, inline=False)

    else:
        for pos, (uid, count) in enumerate(ranking_ordenado, start=1):
            if uid == usuario.id:
                texto = f"{usuario.mention} está em **{pos}º lugar** com **{count} {plural(count)}**"
                if pos == 1:
                    texto += "\n🔥 Parabéns! Você é o mais mencionado!"
                else:
                    diff = max_mentions - count
                    texto += f"\n⬆️ Faltam **{diff} {plural(diff)}** para alcançar o 1º lugar!"
                embed.add_field(
                    name=f"📌 Estatística de {usuario.display_name}:",
                    value=texto,
                    inline=False
                )
                break
        else:
            texto = f"{usuario.mention} ainda não foi mencionado 😢"
            embed.add_field(
                name=f"📌 Estatística de {usuario.display_name}:",
                value=texto,
                inline=False
            )

    embed.set_footer(text="💡 Use !rank para ver o ranking geral e !rank @usuario para estatísticas individuais.")
    return embed

# ---- CARREGAR HISTÓRICO AO INICIAR ----
@bot.event
async def on_ready():
    carregar_ranking()
    print(f"✅ Bot conectado como {bot.user}")

    canal = bot.get_channel(CANAL_ID)
    if canal:
        print("⏳ Processando histórico de menções...")
        async for message in canal.history(limit=None):
            if message.author.bot:
                continue
            if message.mentions:
                for user in message.mentions:
                    if message.author.id not in mention_authors[user.id]:
                        mention_authors[user.id].add(message.author.id)
                        mention_count[user.id] += 1
        salvar_ranking()
        print("✅ Histórico processado.")

# ---- CONTAR NOVAS MENÇÕES ----
@bot.event
async def on_message(message):
    if message.author.bot:
        return
    if message.mentions:
        for user in message.mentions:
            # Só conta se for a primeira vez que esse autor menciona esse usuário
            if message.author.id not in mention_authors[user.id]:
                mention_authors[user.id].add(message.author.id)
                mention_count[user.id] += 1
        salvar_ranking()
    await bot.process_commands(message)

# ---- COMANDO !ranking / !rank ----
@bot.command(name="ranking", aliases=["rank"])
async def ranking(ctx, usuario: discord.Member = None):
    embed = await criar_embed(usuario)
    await ctx.send(embed=embed)

# ---- INICIAR BOT ----
bot.run(TOKEN)
