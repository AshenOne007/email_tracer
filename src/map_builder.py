import folium
from src.geo_scorer import geolocate_hops
TILE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
TILE_ATTR = "Tiles &copy; Esri" 

def build_route_map(hops):
  valid_hops = [h for h in hops if h.get("lat") is not None and h.get("lon") is not None]

  if not valid_hops:
    return folium.Map(location=[20,0], zoom_start=2, tiles=TILE_URL, attr=TILE_ATTR)

  start_coords = [valid_hops[0]["lat"], valid_hops[0]["lon"]]
  route_map = folium.Map(location=start_coords, zoom_start=4, tiles=TILE_URL, attr=TILE_ATTR)

  coordinates = []

  for idx, hop in enumerate(valid_hops, start=1):
    lat = hop["lat"]
    lon = hop["lon"]
    coordinates.append([lat, lon])

    if idx == 1:
      pin_color = "green"
      role = "Origin Server"
    elif idx == len(valid_hops):
      pin_color = "red"
      role = "Final Relay"
    else:
      pin_color = "blue"
      role = "Intermediate Relay"

    popup_html = (
      f"<b> Hop #{idx} ({role})</b><br>"
      f"IP: {hop['ip']}<br>"
      f"Location: {hop['city']}, {hop['country']}<br>"
      f"ISP: {hop['isp']}"
    )

    folium.Marker(
      location=[lat, lon],
      popup=folium.Popup(popup_html, max_width=250),
      tooltip=f"Hop #{idx}: {hop['city']}",
      icon=folium.Icon(color=pin_color),
    ).add_to(route_map)

  if len(coordinates) > 1:
    folium.PolyLine(
      locations=coordinates,
      color="red",
      weight=3,
      opacity=0.8,
    ).add_to(route_map)
    route_map.fit_bounds(coordinates)
  return route_map

if __name__ == "__main__":
  sample_hops = geolocate_hops("samples/sample2.eml")
  email_map = build_route_map(sample_hops)
  email_map.save("test_map.html")
  print("Map saved to test_map.html!")