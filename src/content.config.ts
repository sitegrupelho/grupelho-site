// Content model. Everything editors change lives under src/content/ and is described here.
import { defineCollection } from 'astro:content';
import { glob } from 'astro/loaders';
import { z } from 'astro/zod';

// Image fields hold a path such as "/src/assets/media/members/x.jpg" (see src/lib/media.ts).
const imagePath = z.string();
// Fields an editor may leave empty. The CMS can save those as nothing at all, so both become ''.
const optionalText = z
  .string()
  .nullish()
  .transform((value) => value ?? '');
const optionalList = <T extends z.ZodType>(item: T) =>
  z
    .array(item)
    .nullish()
    .transform((value) => value ?? []);

const video = z.object({
  title: optionalText,
  youtube: optionalText, // empty until the video is on YouTube
  file: optionalText, // name of the downloaded file, for whoever uploads it
  poster: optionalText,
});

const members = defineCollection({
  loader: glob({ pattern: '*.md', base: './src/content/members' }),
  schema: z.object({
    name: z.string(), // shown under the photo
    heading: z.string(), // shown at the top of the bio
    order: z.number(),
    photo: imagePath,
  }),
});

const about = defineCollection({
  loader: glob({ pattern: '*.md', base: './src/content/about' }),
  schema: z.object({ heading: z.string() }),
});

const pages = defineCollection({
  loader: glob({ pattern: '*.md', base: './src/content/pages' }),
  schema: z.object({
    title: z.string(),
    background: optionalText,
    background_fit: z
      .enum(['cover', 'contain'])
      .nullish()
      .transform((value) => value ?? 'cover'),
    background_position: z
      .string()
      .nullish()
      .transform((value) => value || 'center'),
    banner: optionalText,
    videos: optionalList(video),
    gallery: optionalList(imagePath),
  }),
});

const tile = z.object({
  title: optionalText,
  image: imagePath,
  link: optionalText,
  youtube: optionalText,
  video_file: optionalText,
});

const home = defineCollection({
  loader: glob({ pattern: 'home.yml', base: './src/content' }),
  schema: z.object({
    members_title: z.string(),
    sections: z.array(z.object({ title: z.string(), tiles: z.array(tile) })),
    incontri_title: z.string(),
    incontri: z.array(z.object({ image: imagePath, link: optionalText })),
    contact_title: z.string(),
  }),
});

const settings = defineCollection({
  loader: glob({ pattern: 'settings.yml', base: './src/content' }),
  schema: z.object({
    site_title: z.string(),
    back_label: z.string(),
    jotform_form_id: optionalText,
    menu: z.array(z.object({ label: z.string(), target: z.string() })),
    about_languages: z.array(z.object({ label: z.string(), lang: z.string() })),
  }),
});

export const collections = { members, about, pages, home, settings };
