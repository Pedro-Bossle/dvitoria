# Renders do simulador

- `scene.py` — monta e renderiza cada ambiente no Blender (Cycles) e exporta os passes (beauty, difusa, reflexo, cobertura do piso/paredes) em EXR.
  `python3 scene.py -- sala 1440 96` (pip install bpy)
- `process.py` — converte os EXR nos arquivos que o site usa em `rooms/<ambiente>/`.
  `python3 process.py ../rooms sala cozinha quarto banheiro` (pip install OpenEXR opencv-python)
- `logo.py` — gera as versões em SVG da logo em `assets/`.

O site aplica o piso e a parede escolhidos por cima do render, usando a luz de cada passe (WebGL2).
