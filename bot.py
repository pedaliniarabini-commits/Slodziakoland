import discord
from discord.ext import commands
from discord import app_commands
import json
import os

# --- GRAFIKA ASCII ---
ASCII_ART = r"""
@@@@                @%@@
                                       @@@@@@@@@@@@               @@@@@@@@@@%
                                  @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                                 @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%
                                %@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                               @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                              @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                             @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                            @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%
                           @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                          %@@@@@@@@@@@@@@@@@@    @@@@@@@@@@@@@@@@@@    @@@@@@@@@@@@@@@@@@%
                          %@@@@@@@@@@@@@@@@        %@@@@@@@@@@@%@        @@@@@@@@@@@@@@@@@
                          %@@@@@@@@@@@@@@@          @@@@@@@@@@@@          @@@@@@@@@@@@@@@%
                         %@@@@@@@@@@@@@@@@          @@@@@@@@@@@%          %@@@@@@@@@@@@@@@@
                         @@@@@@@@@@@@@@@@@%         @@@@@@@@@@@%         %@@@@@@@@@@@@@@@@@
                         @@@@@@@@@@@@@@@@@@@      %@@@@@@@@@@@@@@@      @@@@@@@@@@@@@@@@@@%
                         %@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%
                         @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%
                         @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@
                         @@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@%
                           @%@@@@@@@@@@@@@%@@   @@@@%@@@@@@@@@%%%@%@@  @@@@@@@@@@@@@@@@@@
                              @@%@@@@@@@@@@@@@                        @%@@@@@@@@@@@%@@
                                   @%@@@@@@@                            @@@@@@%%@
                                         @@                              @@
"""

CONFIG_FILE = "config.json"

def get_input():
    print(ASCII_ART)
    print("=" * 60)
    print("🤖 KONFIGURACJA BOTA DISCORD")
    print("=" * 60)
    token = input("🔑 Podaj Token bota: ").strip()
    guild_id_str = input("🆔 Podaj ID serwera (Guild ID): ").strip()
    try:
        guild_id = int(guild_id_str)
    except ValueError:
        print("\n❌ Błąd: ID serwera musi być liczbą!")
        return get_input()
    return token, guild_id

TOKEN, GUILD_ID = get_input()

intents = discord.Intents.default()
intents.members = True
intents.message_content = True
intents.reactions = True

class MyBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=intents)
        self.config = {}

    async def setup_hook(self):
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r") as f:
                self.config = json.load(f)
        guild = discord.Object(id=GUILD_ID)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        print("🔄 Zsynchronizowano komendy slash.")

bot = MyBot()

# --- WIDOK Z PRZYCISKIEM (WERYFIKACJA) ---
class VerificationView(discord.ui.View):
    def __init__(self, role_id):
        super().__init__(timeout=None)
        self.role_id = role_id

    @discord.ui.button(label="Zweryfikuj się", style=discord.ButtonStyle.green, emoji="✅", custom_id="simple_verify_button")
    async def verify(self, interaction: discord.Interaction, button: discord.ui.Button):
        role = interaction.guild.get_role(self.role_id)
        
        if not role:
            await interaction.response.send_message("❌ Rola nie istnieje. Skontaktuj się z administratorem.", ephemeral=True)
            return
            
        if role in interaction.user.roles:
            await interaction.response.send_message("Posiadasz już tę rolę!", ephemeral=True)
            return

        try:
            await interaction.user.add_roles(role)
            await interaction.response.send_message("✅ Weryfikacja zakończona sukcesem! Miłego pobytu.", ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message("❌ Brak uprawnień do nadania roli. Upewnij się, że rola bota jest wyżej w hierarchii.", ephemeral=True)

# --- KOMENDA SLASH: /weryfikacja-ustaw ---
@bot.tree.command(name="weryfikacja-ustaw", description="Ustawia panel weryfikacji ze zdjęciem (bez kodu).")
@app_commands.describe(
    kanal="Kanał, na którym ma pojawić się panel",
    zdjecie="Obrazek, który wyświetli się na kanale",
    rola="Rola nadawana po kliknięciu przycisku"
)
@app_commands.default_permissions(administrator=True)
async def weryfikacja_ustaw(
    interaction: discord.Interaction, 
    kanal: discord.TextChannel, 
    zdjecie: discord.Attachment, 
    rola: discord.Role
):
    await interaction.response.defer(ephemeral=True)

    if rola >= interaction.guild.me.top_role:
        await interaction.followup.send("❌ Rola musi być niżej w hierarchii niż rola bota!", ephemeral=True)
        return

    if not zdjecie.content_type or not zdjecie.content_type.startswith("image/"):
        await interaction.followup.send("❌ Załączony plik musi być obrazkiem!", ephemeral=True)
        return

    file = await zdjecie.to_file()
    await kanal.send(
        file=file,
        view=VerificationView(rola.id)
    )

    await interaction.followup.send(f"✅ Panel weryfikacji został utworzony na kanale {kanal.mention}.", ephemeral=True)


# --- KOMENDA SLASH: /legitka ---
@bot.tree.command(name="legitka", description="Wysyła wiadomość typu 'Legit check' na obecnym kanale.")
@app_commands.describe(
    zdjecie="Screenshot potwierdzający transakcję",
    oznacz_osobe="Osoba, którą chcesz oznaczyć (opcjonalnie)",
    tekst="Dodatkowy tekst pod zdjęciem (opcjonalnie)"
)
async def legitka(
    interaction: discord.Interaction,
    zdjecie: discord.Attachment,
    oznacz_osobe: discord.Member = None,
    tekst: str = None
):
    await interaction.response.defer()

    if not zdjecie.content_type or not zdjecie.content_type.startswith("image/"):
        await interaction.followup.send("❌ Załączony plik musi być obrazkiem (screenshotem)!", ephemeral=True)
        return

    embed = discord.Embed(
        title="Legit ✅",
        color=discord.Color.orange()
    )

    embed.set_image(url=zdjecie.url)

    description_parts = []
    if tekst:
        description_parts.append(tekst)
    if oznacz_osobe:
        description_parts.append(oznacz_osobe.mention)
    
    if description_parts:
        embed.description = "\n".join(description_parts)

    await interaction.channel.send(embed=embed)
    await interaction.followup.send("✅ Wiadomość Legit została wysłana!", ephemeral=True)


# --- NOWA KOMENDA SLASH: /botmessage ---
@bot.tree.command(name="botmessage", description="Wysyła wiadomość lub plik jako bot na obecnym kanale.")
@app_commands.describe(
    tekst="Treść wiadomości (opcjonalnie)",
    plik="Załącznik, np. zdjęcie lub dokument (opcjonalnie)"
)
@app_commands.default_permissions(administrator=True)
async def botmessage(
    interaction: discord.Interaction,
    tekst: str = None,
    plik: discord.Attachment = None
):
    await interaction.response.defer(ephemeral=True)

    # Sprawdzenie, czy podano przynajmniej jedno z pól
    if not tekst and not plik:
        await interaction.followup.send("❌ Musisz podać przynajmniej tekst lub plik!", ephemeral=True)
        return

    # Wysyłanie na kanał
    try:
        if plik:
            file = await plik.to_file()
            await interaction.channel.send(content=tekst, file=file)
        else:
            await interaction.channel.send(content=tekst)
        
        await interaction.followup.send("✅ Wiadomość została wysłana.", ephemeral=True)
    except discord.Forbidden:
        await interaction.followup.send("❌ Brak uprawnień do wysłania wiadomości na tym kanale.", ephemeral=True)

# --- ZDARZENIE: BOT GOTOWY ---
@bot.event
async def on_ready():
    print("\n" + "=" * 60)
    print(f"✅ Zalogowano jako: {bot.user}")
    print(f"🆔 ID serwera: {GUILD_ID}")
    print("=" * 60)
    guild = bot.get_guild(GUILD_ID)
    if not guild:
        print("❌ Błąd: Bot nie znajduje się na tym serwerze!")
        return
    print(f"🌐 Połączono z serwerem: {guild.name}")
    print("Dostępne komendy: /weryfikacja-ustaw, /legitka, /botmessage")

# --- URUCHOMIENIE ---
if __name__ == "__main__":
    try:
        bot.run(TOKEN)
    except discord.LoginFailure:
        print("\n❌ Błąd: Podano nieprawidłowy Token!")
    except Exception as e:
        print(f"\n❌ Wystąpił błąd: {e}")
