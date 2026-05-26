import os
import tempfile
import webbrowser

import folium


def atvert_karti(lat: float, lon: float, ip: str,
                 pilseta: str, valsts: str, datums: str, laiks: str) -> str:
    karte = folium.Map(location=[lat, lon], zoom_start=10, tiles="OpenStreetMap")

    popup_html = f"""
    <div style="font-family: Arial, sans-serif; min-width: 210px; line-height: 1.6;">
        <h4 style="margin: 0 0 8px 0; color: #1a1a1a;">&#128269; Ūdenszīmes dati</h4>
        <hr style="margin: 0 0 8px 0; border: 1px solid #ccc;">
        <table style="border-collapse: collapse; width: 100%;">
            <tr><td style="color:#777; padding-right:8px;"><b>IP:</b></td>
                <td style="color:#1a1a1a;">{ip}</td></tr>
            <tr><td style="color:#777;"><b>Datums:</b></td>
                <td style="color:#1a1a1a;">{datums}</td></tr>
            <tr><td style="color:#777;"><b>Laiks:</b></td>
                <td style="color:#1a1a1a;">{laiks}</td></tr>
            <tr><td style="color:#777;"><b>Pilsēta:</b></td>
                <td style="color:#1a1a1a;">{pilseta}</td></tr>
            <tr><td style="color:#777;"><b>Valsts:</b></td>
                <td style="color:#1a1a1a;">{valsts}</td></tr>
        </table>
        <hr style="margin: 8px 0 4px 0; border: 1px solid #ccc;">
        <small style="color:#999;">Avots: ip-api.com</small>
    </div>
    """

    folium.Marker(
        location=[lat, lon],
        popup=folium.Popup(popup_html, max_width=260),
        tooltip=f"\U0001f4cd {pilseta}, {valsts}",
        icon=folium.Icon(color="red", icon="info-sign"),
    ).add_to(karte)

    folium.Circle(
        location=[lat, lon], radius=1000,
        color="red", weight=2, fill=True, fill_opacity=0.08,
        tooltip="Aptuvena atrašanās vieta (∼1 km)",
    ).add_to(karte)

    cels = os.path.join(tempfile.gettempdir(), f"udenszime_{ip.replace('.', '_')}.html")
    karte.save(cels)
    webbrowser.open(f"file://{cels}")
    return cels
