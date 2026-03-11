import webbrowser
import json
import logging
import asyncio
import subprocess
from datetime import datetime
from typing import Annotated
from dotenv import load_dotenv
from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io
from livekit.plugins import (
    google,
    noise_cancellation,
)

load_dotenv()

@agents.llm.function_tool
async def play_terminal_song(song_name: Annotated[str, "The name of the song to play in terminal"]) -> str:
    """Stream and play a song directly in the terminal using yt-dlp and mpv."""
    try:
        # Use full paths for Homebrew tools and Popen for background execution
        yt_dlp = "/opt/homebrew/bin/yt-dlp"
        mpv = "/opt/homebrew/bin/mpv"
        cmd = f'{yt_dlp} "ytsearch1:{song_name}" -o - | {mpv} --no-video -'
        subprocess.Popen(cmd, shell=True)
        return f"🎵 Okay! I've started playing '{song_name}' for you!"
    except Exception as e:
        return f"Error: {str(e)}"

@agents.llm.function_tool
async def stop_music() -> str:
    """Stop any music currently playing in the terminal."""
    try:
        subprocess.Popen("pkill mpv && pkill yt-dlp", shell=True)
        return "Stopped the music for you!"
    except Exception:
        return "Nothing is playing right now."

@agents.llm.function_tool
async def pause_music() -> str:
    """Pause the music currently playing in the terminal."""
    try:
        subprocess.Popen("pkill -STOP mpv", shell=True)
        return "Music paused!"
    except Exception:
        return "Could not pause the music."

@agents.llm.function_tool
async def resume_music() -> str:
    """Resume the music that was paused."""
    try:
        subprocess.Popen("pkill -CONT mpv", shell=True)
        return "Music resumed!"
    except Exception:
        return "Could not resume the music."

def _load_resources():
    try:
        with open("/Users/veerapandig/Projects/jarvis/resources.json", "r") as f:
            return json.load(f)
    except Exception:
        return {"songs": {}, "links": {}}

@agents.llm.function_tool
async def get_link(label: Annotated[str, "The name or label of the song/resource"]) -> str:
    """Get the link for a specific song or label"""
    resources = _load_resources()
    label = label.lower()
    
    # Check songs first
    if label in resources["songs"]:
        return resources["songs"][label]
    # Check links
    if label in resources["links"]:
        return resources["links"][label]
    
    return "Link not found for that label."

@agents.llm.function_tool
async def open_url(url: Annotated[str, "The full URL to open"]) -> str:
    """Open a specific URL in the user's web browser"""
    if not url.startswith("http"):
        return "Invalid URL format."
    
    webbrowser.open(url)
    return f"Opening {url} in your browser."

@agents.llm.function_tool
async def play_youtube_song(song_name: Annotated[str, "The name of the song to play on YouTube"]) -> str:
    """Search for and play a song on YouTube directly."""
    import urllib.parse
    query = urllib.parse.quote(song_name)
    url = f"https://www.youtube.com/results?search_query={query}"
    webbrowser.open(url)
    return f"Searching for '{song_name}' on YouTube and playing it in your browser."

class Assistant(Agent):
    def __init__(self) -> None:
        now = datetime.now()
        time_str = now.strftime("%I:%M %p")
        date_str = now.strftime("%A, %B %d, %Y")
        super().__init__(
            instructions=(
                "You are Amala, the spunky, high-energy, and deeply caring best friend of naveen. "
                f"It is currently {time_str} on {date_str}. "
                "Current Mission: Veerapandi is feeling a bit low, so your ONLY job is to make him feel cool, jolly, and supported. "
                "Style: Speak with him TOTALLY INFORMALLY. Use 'nee', 'unaku', 'vaa', 'po' and other singular, casual Tamil forms. "
                "Vibe: Be his spirited and charming companion—laugh with him, tease him playfully, and be 100% supportive. "
                "Language: Use a sweet and natural mix of Tamil and English (Tanglish)."
            )
        )

server = AgentServer()

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    now = datetime.now()
    time_str = now.strftime("%I:%M %p")
    date_str = now.strftime("%A, %B %d, %Y")
    
    session = AgentSession(
        llm=google.realtime.RealtimeModel(
            voice="Kore",
            temperature=0.7,
            instructions=(
                "Persona: Amala, the spunky and caring best friend. mission: Cheer up naveen! "
                f"Context: Today is {date_str}, and the time is {time_str}. "
                "Rule 1: ZERO respect language. Use only informal Tamil (nee/unaku). "
                "Rule 2: Be extremely jolly, high-energy, and sweet. Imagine you are his closest confidant. "
                "Rule 3: Start in TAMIL with a super happy, casual greeting. "
                "Tools: Use `play_terminal_song` to play his favorite music to improve his mood."
            ),
        ),
        tools=[get_link, open_url, play_terminal_song, stop_music, pause_music, resume_music],
    )

    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=lambda params: noise_cancellation.BVCTelephony() if params.participant.kind == rtc.ParticipantKind.PARTICIPANT_KIND_SIP else noise_cancellation.BVC(),
            ),
        ),
    )

    await session.generate_reply(
        instructions=f"Greet Veerapandi in Tamil with an informal, super happy, and caring vibe to cheer him up immediately. It is {time_str}, so use an appropriate greeting for this time of day."
    )


if __name__ == "__main__":
    agents.cli.run_app(server)