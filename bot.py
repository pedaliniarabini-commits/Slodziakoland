import discord
from discord.ext import commands
from discord import app_commands
import os

# --- KONFIGURACJA POD RAILWAY ---
TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID_STR = os.getenv("GUILD_ID")

if not TOKEN or not GUILD_ID_STR:
    print("❌ Błąd: Brak zmiennych środowiskowych DISCORD_TOKEN lub GUILD_ID!")
    exit(1)

GUILD_ID = int(GUILD_ID_STR)

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.reactions = True

class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self):
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print("🔄 Zsynchronizowano komendy slash.")

bot = MyBot()

# --- WIDOK WERYFIKACJI ---
class VerificationView(discord.ui.View):
    def __init__(self, role_id):
        super().__init__(timeout=None)
        self.role_id = role_id

    @discord.ui.button(label="Zweryfikuj się", style=discord.ButtonStyle.green, emoji="✅", custom_id="simple_verify_button")
    async def verify(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.role_id)
        if not role:
            await interaction.response.send_message("❌ Rola nie istnieje.", ephemeral=True)
            return
        if role in interaction.user.roles:
            await interaction.response.send_message("Posiadasz już tę rolę!", ephemeral=True)
            return
        try:
            await interaction.user.add_roles(role)
            await interaction.response.send_message("✅ Weryfikacja zakończona sukcesem!", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Brak uprawnień do nadania roli.", ephemeral=True)

# --- KOMENDY ---
@bot.tree.command(name="weryfikacja-ustaw", description="Ustawia panel weryfikacji ze zdjęciem.")
@app_commands.describe(kanal="Kanał", zdjecie="Obrazek", rola="Rola do nadania")
@app_commands.default_permissions(administrator=True)
async def weryfikacja_ustaw(interaction: discord.Interaction, kanal: discord.TextChannel, zdjecie: discord.Attachment, rola: discord.Role):
    await interaction.response.defer(ephemeral=True)
    if rola >= interaction.guild.me.top_role:
        await interaction.followup.send("❌ Rola musi być niżej w hierarchii niż rola bota!", ephemeral=True)
        return
    if not zdjecie.content_type or not zdjecie.content_type.startswith("image/"):
        await interaction.followup.send("❌ To nie jest obrazek!", ephemeral=True)
        return
    file = await zdjecie.to_file()
    await kanal.send(file=file, view=VerificationView(rola.id))
    await interaction.followup.send("✅ Panel weryfikacji utworzony.", ephemeral=True)

@bot.tree.command(name="legitka", description="Wysyła wiadomość Legit.")
@app_commands.describe(zdjecie="Screenshot", oznacz_osobe="Osoba (opcjonalnie)", tekst="Tekst (opcjonalnie)")
async def legitka(interaction: discord.Interaction, zdjecie: discord.Attachment, oznacz_osobe: discord.Member = None, tekst: str = None):
    await interaction.response.defer()
    if not zdjecie.content_type or not zdjecie.content_type.startswith("image/"):
        await interaction.followup.send("❌ To nie jest obrazek!", ephemeral=True)
        return
    embed = discord.Embed(title="Legit ✅", color=discord.Color.orange())
    embed.set_image(url=zdjecie.url)
    parts = []
    if tekst: parts.append(tekst)
    if oznacz_osobe: parts.append(oznacz_osobe.mention)
    if parts: embed.description = "\n".join(parts)
    await interaction.channel.send(embed=embed)
    await interaction.followup.send("✅ Wysłano!", ephemeral=True)

@bot.tree.command(name="botmessage", description="Wysyła wiadomość/plik jako bot.")
@app_commands.describe(tekst="Tekst (opcjonalnie)", plik="Plik (opcjonalnie)")
@app_commands.default_permissions(administrator=True)
async def botmessage(interaction: discord.Interaction, tekst: str = None, plik: discord.Attachment = None):
    await interaction.response.defer(ephemeral=True)
    if not tekst and not plik:
        await interaction.followup.send("❌ Podaj tekst lub plik!", ephemeral=True)
        return
    try:
        if plik:
            file = await plik.to_file()
            await interaction.channel.send(content=tekst, file=file)
        else:
            await interaction.channel.send(content=tekst)
        await interaction.followup.send("✅ Wysłano.", ephemeral=True)
    except discord.Forbidden:
        await interaction.followup.send("❌ Brak uprawnień.", ephemeral=True)

@bot.event
async def on_ready():
    print(f"✅ Zalogowano jako: {bot.user}")
    print("Dostępne komendy: /weryfikacja-ustaw, /legitka, /botmessage")

if __name__ == "__main__":
    bot.run(TOKEN)
