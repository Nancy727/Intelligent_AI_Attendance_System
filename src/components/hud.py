"""Top biometric status HUD with live camera and microphone pills."""

import streamlit as st


def render_hud(camera_active: bool = False, voice_recording: bool = False) -> None:
    """Show the live biometric status bar.

    Camera and microphone states come from the current screen state.
    """
    camera = "Active" if camera_active else "Standby"
    camera_class = "ok" if camera_active else "idle"
    voice = "Recording" if voice_recording else "Ready"
    voice_class = "live" if voice_recording else "idle"

    hud_html = f"""
    <div class="hud">
      <div class="pill {camera_class}"><span class="dot"></span>Camera Feed: {camera}</div>
      <div class="pill {voice_class}"><span class="dot"></span>Voice Mic: {voice}</div>
    </div>
    <style>
      html, body {{ margin:0; padding:0; background: transparent; overflow: hidden; }}
      .hud {{
        display: flex; flex-wrap: wrap; gap: 8px; align-items: center;
        font-family: 'Plus Jakarta Sans', 'Segoe UI', sans-serif;
        padding: 2px 0;
      }}
      .pill {{
        display: inline-flex; align-items: center; gap: 7px;
        padding: 7px 12px; border-radius: 999px;
        font-size: 12.5px; font-weight: 700; color: #0f172a;
        background: linear-gradient(180deg, rgba(255,255,255,.94), rgba(255,255,255,.76));
        border: 1px solid rgba(148,163,184,.28);
        box-shadow: 0 8px 18px rgba(15,23,42,.08);
        transition: transform .18s ease, box-shadow .18s ease;
      }}
      .pill:hover {{ transform: translateY(-2px); box-shadow: 0 12px 22px rgba(15,23,42,.12); }}
      .dot {{ width: 8px; height: 8px; border-radius: 999px; background: #94a3b8; }}
      .pill.ok {{ border-color: rgba(30,64,175,.24); background: linear-gradient(135deg, rgba(30,64,175,.10), rgba(14,165,233,.08)); color: #1e40af; }}
      .pill.ok .dot {{ background: linear-gradient(135deg, #1e40af, #0ea5e9); animation: pulse 1.8s ease-in-out infinite; }}
      .pill.live {{ border-color: rgba(217,119,6,.30); background: rgba(217,119,6,.10); color: #d97706; }}
      .pill.live .dot {{ background: #d97706; animation: pulse 1s ease-in-out infinite; }}
      .pill.idle {{ color: #475569; }}
      @keyframes pulse {{
        0%, 100% {{ box-shadow: 0 0 0 0 rgba(30,64,175,.25); }}
        50% {{ box-shadow: 0 0 0 5px rgba(30,64,175,0); }}
      }}
    </style>
    """
    st.iframe(hud_html, height=48)
