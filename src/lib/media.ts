// Turns the image paths stored in content files into optimised images.
// Content stores plain paths ("/src/assets/media/...") so the CMS can write them;
// the build resizes and converts every image to WebP, whatever size was uploaded.
import type { ImageMetadata } from 'astro';
import { getImage } from 'astro:assets';

const files = import.meta.glob<{ default: ImageMetadata }>(
  '/src/assets/media/**/*.{jpg,jpeg,png,webp,gif,JPG,JPEG,PNG}',
  { eager: true },
);

export function media(path: string): ImageMetadata {
  const found = files[path];
  if (!found) {
    throw new Error(`Image not found: "${path}". Content files must point at a file under /src/assets/media/.`);
  }
  return found.default;
}

export interface Sized {
  src: string;
  width: number;
  height: number;
}

/** A WebP copy no wider or taller than `max` pixels. GIFs are passed through to keep their animation. */
export async function sized(path: string, max: number, quality = 78): Promise<Sized> {
  const meta = media(path);
  if (meta.format === 'gif') {
    return { src: meta.src, width: meta.width, height: meta.height };
  }
  const scale = Math.min(1, max / Math.max(meta.width, meta.height));
  const width = Math.round(meta.width * scale);
  const height = Math.round(meta.height * scale);
  const out = await getImage({ src: meta, width, height, format: 'webp', quality });
  return { src: out.src, width, height };
}
