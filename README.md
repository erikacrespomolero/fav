<!--
Universidad de La Laguna
Escuela Superior de Ingeniería y Tecnología
Grado en Ingeniería Informática
Sistemas Inteligentes
Curso: 4o
Autores: Candela, Andrés y Érika
-->
# Fashion Victim (Fav)

Prototipo de armario digital inteligente: digitaliza prendas con visión por computadora,
las guarda en una base de datos y recomienda atuendos según ocasión, clima y preferencias
aprendidas del feedback del usuario.

## Estructura

```
main.py                  Punto de entrada (streamlit run main.py)
requirements.txt
fav/
  config.py              Ajustes y constantes (paleta, categorías, pesos)
  models.py              Dataclasses: Garment, Context, Outfit, Detection, ScanResult
  vision/                Digitalización: detección, fondo, color, patrón, entrenamiento
  storage/               SQLite: prendas, interacciones, preferencias
  recommendation/        Clima, contexto, puntuación, recomendador, explicaciones
  learning/              Aprendizaje a partir del feedback
  ui/                    Interfaz web (Streamlit), una clase por página
```

## Instalación y ejecución

```
python3 -m venv .venv && source .venv/bin/activate
python3 -m pip install -r requirements.txt
python3 -m streamlit run main.py
```

La primera vez que se analiza una foto, `rembg` descarga el modelo de segmentación (decenas de MB para `silueta`, cientos para BiRefNet).

## Cuentas, interfaz y otros dispositivos

- Al abrir la app aparece la pantalla de bienvenida: se puede iniciar sesión o crear una cuenta (usuario y contraseña de 8+ caracteres). Las contraseñas se guardan con hash PBKDF2 y sal, nunca en claro. Cada usuario ve solo su armario.
- Los datos que ya existían con otro nombre (por ejemplo `demo`) se recuperan creando una cuenta con ese mismo nombre.
- Cada sección tiene su animal como botón y su fondo (`assets/`). Los fondos de sección son un azulejo que se repite; el de bienvenida es el collage sin márgenes blancos.
- Para entrar desde otro dispositivo de la misma red: `streamlit run main.py --server.address 0.0.0.0` y abrir la "Network URL" que muestra la terminal. Desde fuera de la red hace falta alojar la app en un servidor; la conexión no va cifrada (HTTPS) sin configuración adicional y la sesión se cierra al recargar la página.
- Requiere `streamlit>=1.39` para que los botones con imagen funcionen.

## Rendimiento en CPU

- Por defecto se usa el modelo `isnet-general-use` para quitar el fondo (en una prueba con 8 imágenes recortó mejor que `silueta` y `u2netp`). Para más velocidad, cambia `background_model` a `u2netp` en `config.py`. BiRefNet (`birefnet-general-lite`) es más pesado y no se ha medido.
- El recorte se limpia después: máscara binaria con bordes suaves y sin huecos, para que la prenda no quede semitransparente.
- Las fotos se reducen a 1280 px de lado largo y se procesan como máximo 6 prendas por foto (`max_image_side`, `max_detections`).
- Los tiempos de cada etapa se muestran en la terminal donde corre Streamlit.

## Pesos del detector de prendas

La app funciona sin pesos (trata la foto como una sola prenda y se elige la categoría a
mano), pero para detección automática hay que colocar un YOLOv8 entrenado con ropa en
`models/clothing_detector.pt`. Dos opciones:

1. Descargar uno ya entrenado (Hugging Face o Roboflow Universe, buscando "YOLOv8 clothing detection").
2. Entrenarlo con DeepFashion2 (ver la sección siguiente) o con otro dataset en formato YOLO:
   `python -m fav.vision.detector_trainer ruta/dataset.yaml`
   Imprime el mAP@0.5 para compararlo con el objetivo del acta (0,85).

Las etiquetas del modelo se traducen a categorías del armario en `CATEGORY_BY_LABEL` (`config.py`).

## Entrenamiento con DeepFashion2 (Google Colab)

1. Pide acceso a DeepFashion2 en su repositorio oficial (switchablenorms/DeepFashion2) y descárgalo.
2. Sube a tu Drive, en `MyDrive/fav/`, el zip de este proyecto. DeepFashion2 (`train` y `validation`, ya descomprimido) puede estar sincronizado desde tu ordenador con Drive para escritorio (aparece en `Computers`).
3. Abre `train_detector_colab.ipynb` en Colab con GPU y ejecuta las celdas en orden.
4. Copia el `clothing_detector.pt` resultante a `models/`.

`fav/vision/deepfashion2_converter.py` convierte las anotaciones al formato YOLO. Por defecto
excluye los vestidos (la app no tiene esa categoría) y usa una muestra de 20.000 imágenes de
entrenamiento y 3.000 de validación; se cambia en el notebook con `split_limits`.

**Importante:** DeepFashion2 no incluye calzado, así que el detector no reconocerá zapatos.
Para escanearlos, elige la categoría "shoes" a mano. El mAP se mide con el conjunto de
validación del propio dataset; conviene comprobarlo además con fotos propias de armario.

## Cómo funciona

1. **Escaneo**: YOLOv8 detecta prendas -> BiRefNet quita el fondo de cada recorte ->
   K-means obtiene el color dominante -> la densidad de bordes decide liso/estampado.
   El usuario confirma o corrige los atributos antes de guardar.
2. **Contexto**: el texto libre se interpreta (ocasión), se suma el estilo y la temperatura
   de Open-Meteo (con caché y valor de respaldo si la API falla).
3. **Recomendación híbrida**: puntuación = contenido (abrigo y formalidad frente al contexto)
   + preferencias personales + preferencias colaborativas (media de otros usuarios) +
   armonía de color. Se muestran las 3 mejores, con un 10 % de exploración.
4. **Aprendizaje**: aceptar (+1), rechazar (-1) o modificar (mantenidas +0,5, quitadas -0,5,
   añadidas +1) actualiza el peso de cada rasgo (color, tipo, patrón) con
   `peso += tasa * (recompensa - peso)`.
5. **Métricas**: porcentaje de aceptadas o modificadas y eventos registrados.

## Limitaciones del prototipo (frente al acta)

- Aprendizaje: bandido contextual incremental, no PPO/RLHF completo (necesitaría un modelo de recompensa y muchos datos).
- Contexto: reglas por palabras clave; `ContextParser._detect_occasion` es el punto donde enchufar BERT o un LLM ligero.
- Segmentación: solo BiRefNet; SAM no se incluye para mantener la simplicidad.
- Material: se sugiere con CLIP en modo zero-shot ponderado por lo común que es cada material en cada tipo de prenda (supuestos, no datos medidos); sin validar y poco fiable entre algodón y sintético. El usuario lo confirma.
- Abrigo y formalidad: valores iniciales según el tipo de prenda y el material (tablas en `garment_profile.py`), que el usuario puede ajustar. Se desactiva con `material_model = None` en `config.py`.
- Vestidos y calzado: sin categoría propia o sin detección con DeepFashion2 (se corrigen a mano).
- Almacenamiento local en SQLite en lugar de DynamoDB/AlloyDB; sin autenticación (usuario por nombre).
- Latencia y precisión del objetivo (p95 <= 3 s, mAP 0,85) deben medirse con los pesos reales.
