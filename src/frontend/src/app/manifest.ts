import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "WasilahFiqh | Asisten Fikih Bersanad",
    short_name: "WasilahFiqh",
    description:
      "Asisten pencarian rujukan fikih bersanad berbasis kitab Mazhab Syafi'i (Safinatun Najah, Kasyifatus Saja, Fathul Qorib) dan Fatwa MUI / DSN-MUI.",
    start_url: "/",
    scope: "/",
    display: "standalone",
    orientation: "portrait-primary",
    background_color: "#F5F3FF",
    theme_color: "#7C3AED",
    lang: "id",
    categories: ["education", "books", "reference"],
    icons: [
      {
        src: "/icons/icon-192.png",
        sizes: "192x192",
        type: "image/png",
      },
      {
        src: "/icons/icon-512.png",
        sizes: "512x512",
        type: "image/png",
      },
      {
        src: "/icons/icon-512-maskable.png",
        sizes: "512x512",
        type: "image/png",
        purpose: "maskable",
      },
      {
        src: "/icons/icon.svg",
        sizes: "any",
        type: "image/svg+xml",
      },
    ],
  };
}
