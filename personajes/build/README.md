# Armar personajes sin Roblox instalado

El `new_character.py` del motor necesita Roblox instalado (Windows). Estos scripts arman un personaje
con las piezas que ya trae el motor (o con tus propias plantillas 585x559) y lo dejan en
`assets/avatars_classic/<nombre>/`, listo para los videos.

1. `python3 texmap.py ../../assets/avatars_classic/jax/avatar.json texmap.npz` (una vez)
2. En Python: `make_char.build('nombre', base='ben', skin='#E0AC86', shirt_from='jax', pants_from='dad', hair_from='zoe', face='...png')`
   o con plantillas propias: `shirt_tpl='camisa.png', pants_tpl='pantalon.png'`; `hair_color=('#oscuro','#claro')` recolorea el pelo.
3. Foto: `python3 render.py -- salida.png 180 ../../assets/avatars_classic/nombre ...` (necesita `pip install bpy`)
