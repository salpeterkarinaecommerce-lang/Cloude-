/*
  CONTENIDO AUDIOVISUAL DE CADA PROYECTO
  ======================================
  Acá cargás lo que se ve cuando alguien toca una tarjeta de proyecto.
  Pegá un link por línea, entre comillas y con una coma al final.

  Sirven:
   - Reels o posteos de Instagram  → "https://www.instagram.com/reel/XXXXXXX/"
   - Videos de TikTok              → "https://www.tiktok.com/@usuario/video/1234567890"
   - YouTube / Shorts              → "https://youtube.com/shorts/XXXXXXX"
   - Google Drive (compartido como "cualquier persona con el link") → "https://drive.google.com/file/d/XXXXXXX/view"
   - Archivos propios dentro de la carpeta media/ → "media/bors/video1.mp4" o "media/bors/foto1.jpg"

   - Un carrusel (varias imágenes que se deslizan en un mismo recuadro):
       { carrusel: ["media/marca/1.jpg", "media/marca/2.jpg", "media/marca/3.jpg"] },
   - Un video propio con imagen de portada:
       { src: "media/marca/video.mp4", poster: "media/marca/video.jpg" },

  Mientras una marca no tenga nada cargado, se muestran recuadros de muestra.

  PORTADAS: la imagen que se ve en la tarjeta antes de tocarla (más abajo, PROYECTOS_PORTADAS).
*/
window.PROYECTOS_MEDIA = {
  primerprecio: [
    { src: "media/primerprecio/frena.mp4", poster: "media/primerprecio/frena.jpg" },
    { src: "media/primerprecio/azucar.mp4", poster: "media/primerprecio/azucar.jpg" },
    { src: "media/primerprecio/calidad-mesa.mp4", poster: "media/primerprecio/calidad-mesa.jpg" },
    { src: "media/primerprecio/productos.mp4", poster: "media/primerprecio/productos.jpg" },
    "media/primerprecio/receta-pasta.jpg",
    "media/primerprecio/duraznos.jpg",
    "media/primerprecio/merienda.jpg",
    "media/primerprecio/huerta-organica.jpg",
  ],
  arcoiris: [
    { src: "media/arcoiris/babyfloat.mp4", poster: "media/arcoiris/babyfloat.jpg" },
    { src: "media/arcoiris/babyfloat-3d.mp4", poster: "media/arcoiris/babyfloat-3d.jpg" },
    { src: "media/arcoiris/max-30.mp4", poster: "media/arcoiris/max-30.jpg" },
    { src: "media/arcoiris/big-28.mp4", poster: "media/arcoiris/big-28.jpg" },
    { src: "media/arcoiris/max-30-doble-pillow.mp4", poster: "media/arcoiris/max-30-doble-pillow.jpg" },
    { src: "media/arcoiris/fabrica-espuma.mp4", poster: "media/arcoiris/fabrica-espuma.jpg" },
    { src: "media/arcoiris/almohadones.mp4", poster: "media/arcoiris/almohadones.jpg" },
    { src: "media/arcoiris/cubos-espuma.mp4", poster: "media/arcoiris/cubos-espuma.jpg" },
    { src: "media/arcoiris/local.mp4", poster: "media/arcoiris/local.jpg" },
  ],
  bors: [
    { src: "media/bors/video-1.mp4", poster: "media/bors/video-1.jpg" },
    { src: "media/bors/video-2.mp4", poster: "media/bors/video-2.jpg" },
    { src: "media/bors/video-3.mp4", poster: "media/bors/video-3.jpg" },
    { src: "media/bors/video-4.mp4", poster: "media/bors/video-4.jpg" },
    { src: "media/bors/video-5.mp4", poster: "media/bors/video-5.jpg" },
    { src: "media/bors/video-6.mp4", poster: "media/bors/video-6.jpg" },
    { carrusel: [
      "media/bors/la-mina-1.jpg", "media/bors/la-mina-2.jpg", "media/bors/la-mina-3.jpg",
      "media/bors/la-mina-4.jpg", "media/bors/la-mina-5.jpg", "media/bors/la-mina-6.jpg",
      "media/bors/la-mina-7.jpg", "media/bors/la-mina-8.jpg", "media/bors/la-mina-9.jpg",
    ] },
    "media/bors/polos.jpg",
    "media/bors/sweaters.jpg",
    "media/bors/sucursales.jpg",
    "media/bors/comunidad-whatsapp.jpg",
    "media/bors/escribinos.jpg",
    "media/bors/que-podes-hacer.jpg",
  ],
  "770import": [
    { src: "media/770import/once.mp4", poster: "media/770import/once.jpg" },
    { src: "media/770import/mayoristas.mp4", poster: "media/770import/mayoristas.jpg" },
    { src: "media/770import/reposeras-conservadoras.mp4", poster: "media/770import/reposeras-conservadoras.jpg" },
    { src: "media/770import/envios.mp4", poster: "media/770import/envios.jpg" },
    { src: "media/770import/navidad.mp4", poster: "media/770import/navidad.jpg" },
    { src: "media/770import/reposeras.mp4", poster: "media/770import/reposeras.jpg" },
    { carrusel: [
      "media/770import/carrusel-1.jpg", "media/770import/carrusel-2.jpg",
      "media/770import/carrusel-3.jpg", "media/770import/carrusel-4.jpg",
    ] },
    "media/770import/canilla.jpg",
    "media/770import/todo-para-tu-local.jpg",
  ],
  culturatech: [
    { src: "media/culturatech/video-1.mp4", poster: "media/culturatech/video-1.jpg" },
    { src: "media/culturatech/video-2.mp4", poster: "media/culturatech/video-2.jpg" },
    { src: "media/culturatech/video-3.mp4", poster: "media/culturatech/video-3.jpg" },
  ],
  profecanle: [
    { src: "media/profecanle/video-1.mp4", poster: "media/profecanle/video-1.jpg" },
    { src: "media/profecanle/video-2.mp4", poster: "media/profecanle/video-2.jpg" },
    { src: "media/profecanle/video-3.mp4", poster: "media/profecanle/video-3.jpg" },
    { src: "media/profecanle/video-4.mp4", poster: "media/profecanle/video-4.jpg" },
    { src: "media/profecanle/video-5.mp4", poster: "media/profecanle/video-5.jpg" },
    { src: "media/profecanle/video-6.mp4", poster: "media/profecanle/video-6.jpg" },
    { src: "media/profecanle/video-7.mp4", poster: "media/profecanle/video-7.jpg" },
    { src: "media/profecanle/video-8.mp4", poster: "media/profecanle/video-8.jpg" },
    { src: "media/profecanle/video-9.mp4", poster: "media/profecanle/video-9.jpg" },
    { src: "media/profecanle/video-10.mp4", poster: "media/profecanle/video-10.jpg" },
    { src: "media/profecanle/video-11.mp4", poster: "media/profecanle/video-11.jpg" },
    { src: "media/profecanle/video-12.mp4", poster: "media/profecanle/video-12.jpg" },
    { src: "media/profecanle/video-13.mp4", poster: "media/profecanle/video-13.jpg" },
    { src: "media/profecanle/video-14.mp4", poster: "media/profecanle/video-14.jpg" },
    { src: "media/profecanle/video-15.mp4", poster: "media/profecanle/video-15.jpg" },
    { src: "media/profecanle/video-16.mp4", poster: "media/profecanle/video-16.jpg" },
    { src: "media/profecanle/video-17.mp4", poster: "media/profecanle/video-17.jpg" },
    { src: "media/profecanle/video-18.mp4", poster: "media/profecanle/video-18.jpg" },
    { src: "media/profecanle/video-19.mp4", poster: "media/profecanle/video-19.jpg" },
    { src: "media/profecanle/video-20.mp4", poster: "media/profecanle/video-20.jpg" },
    "media/profecanle/historia-entrenar.jpg",
    "media/profecanle/historia-proceso.jpg",
  ],
  edithrosato: [
    { src: "media/edithrosato/primer-baile.mp4", poster: "media/edithrosato/primer-baile.jpg" },
    { src: "media/edithrosato/por-que-event-planner.mp4", poster: "media/edithrosato/por-que-event-planner.jpg" },
    { src: "media/edithrosato/good-morning.mp4", poster: "media/edithrosato/good-morning.jpg" },
    { src: "media/edithrosato/tips-planificar.mp4", poster: "media/edithrosato/tips-planificar.jpg" },
    { src: "media/edithrosato/vals.mp4", poster: "media/edithrosato/vals.jpg" },
    { src: "media/edithrosato/fiesta.mp4", poster: "media/edithrosato/fiesta.jpg" },
    { src: "media/edithrosato/salon.mp4", poster: "media/edithrosato/salon.jpg" },
    { src: "media/edithrosato/aftermovie.mp4", poster: "media/edithrosato/aftermovie.jpg" },
    { src: "media/edithrosato/noche-fiesta.mp4", poster: "media/edithrosato/noche-fiesta.jpg" },
    { src: "media/edithrosato/antes-despues.mp4", poster: "media/edithrosato/antes-despues.jpg" },
    { src: "media/edithrosato/ambientacion.mp4", poster: "media/edithrosato/ambientacion.jpg" },
    { src: "media/edithrosato/espacios.mp4", poster: "media/edithrosato/espacios.jpg" },
    { src: "media/edithrosato/obsessed.mp4", poster: "media/edithrosato/obsessed.jpg" },
    "media/edithrosato/hecho-realidad.jpg",
    "media/edithrosato/dia-event-planner.jpg",
    "media/edithrosato/fotos-fiesta.jpg",
  ],
  babypanda: [
    { src: "media/babypanda/estamos-online.mp4", poster: "media/babypanda/estamos-online.jpg" },
    { src: "media/babypanda/ventas-mayoristas.mp4", poster: "media/babypanda/ventas-mayoristas.jpg" },
    { src: "media/babypanda/nuevos-estampados.mp4", poster: "media/babypanda/nuevos-estampados.jpg" },
    { src: "media/babypanda/bebes.mp4", poster: "media/babypanda/bebes.jpg" },
    { src: "media/babypanda/enteritos.mp4", poster: "media/babypanda/enteritos.jpg" },
    { src: "media/babypanda/percheros.mp4", poster: "media/babypanda/percheros.jpg" },
    { src: "media/babypanda/mantitas.mp4", poster: "media/babypanda/mantitas.jpg" },
    { src: "media/babypanda/cuidado-prendas.mp4", poster: "media/babypanda/cuidado-prendas.jpg" },
    { src: "media/babypanda/tips-mamas.mp4", poster: "media/babypanda/tips-mamas.jpg" },
    "media/babypanda/bodies.jpg",
    "media/babypanda/sorteo-flash.jpg",
    "media/babypanda/set-pintitas.jpg",
    "media/babypanda/cyber-monday-2.jpg",
    "media/babypanda/promo-especial.jpg",
    "media/babypanda/liquidacion.jpg",
    "media/babypanda/temporada-invierno.jpg",
    "media/babypanda/buscas-ropita.jpg",
    "media/babypanda/cyber-monday.jpg",
    "media/babypanda/sorteo.jpg",
    "media/babypanda/envios.jpg",
    "media/babypanda/temporada-winter.jpg",
  ],
  tdcg: [
    { src: "media/tdcg/video-1.mp4", poster: "media/tdcg/video-1.jpg" },
    { src: "media/tdcg/video-2.mp4", poster: "media/tdcg/video-2.jpg" },
    { src: "media/tdcg/video-3.mp4", poster: "media/tdcg/video-3.jpg" },
    { src: "media/tdcg/video-4.mp4", poster: "media/tdcg/video-4.jpg" },
    { src: "media/tdcg/testimonios.mp4", poster: "media/tdcg/testimonios.jpg" },
    { carrusel: [
      "media/tdcg/60-canciones-1.jpg", "media/tdcg/60-canciones-2.jpg",
      "media/tdcg/60-canciones-3.jpg", "media/tdcg/60-canciones-4.jpg",
    ] },
    "media/tdcg/boleros.jpg",
    "media/tdcg/historia-amazon.jpg",
    "media/tdcg/historia-catolico.jpg",
    "media/tdcg/feed.jpg",
  ],
  tabano: [
    { src: "media/tabano/video-1.mp4", poster: "media/tabano/video-1.jpg" },
    { src: "media/tabano/video-2.mp4", poster: "media/tabano/video-2.jpg" },
    { src: "media/tabano/video-3.mp4", poster: "media/tabano/video-3.jpg" },
    { src: "media/tabano/video-4.mp4", poster: "media/tabano/video-4.jpg" },
    { src: "media/tabano/video-5.mp4", poster: "media/tabano/video-5.jpg" },
    { src: "media/tabano/video-6.mp4", poster: "media/tabano/video-6.jpg" },
    { src: "media/tabano/video-7.mp4", poster: "media/tabano/video-7.jpg" },
    { src: "media/tabano/video-8.mp4", poster: "media/tabano/video-8.jpg" },
    { src: "media/tabano/video-9.mp4", poster: "media/tabano/video-9.jpg" },
  ],
  rocha: [
  ],
  distribuidora: [
    { src: "media/icano/spot.mp4", poster: "media/icano/spot.jpg" },
    "media/icano/flyer-felpita.jpg",
    "media/icano/flyer-crush.jpg",
  ],
  filmmaker: [
  ],
};

window.PROYECTOS_PORTADAS = {
  arcoiris: "media/arcoiris/portada.jpg",
  distribuidora: "media/icano/portada.jpg",
  "770import": "media/770import/portada.jpg",
  bors: "media/bors/polos.jpg",
  culturatech: "media/culturatech/portada.jpg",
  profecanle: "media/profecanle/portada.jpg",
  tabano: "media/tabano/portada.jpg",
  tdcg: "media/tdcg/portada.jpg",
  babypanda: "media/babypanda/portada.jpg",
  edithrosato: "media/edithrosato/portada.jpg",
  primerprecio: "media/primerprecio/portada.jpg",
};
