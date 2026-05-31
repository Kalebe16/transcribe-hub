type User = {
  id: number;
  email: string;
  created_at: string;
};

type Audio = {
  id: number;
  title: string;
  original_filename: string;
  transcription: string;
  created_at: string;
  updated_at: string;
};

type AudiosPage = {
  audios: Audio[];
  total_audios: number;
  page: number;
  page_size: number;
  total_pages: number;
  previous_page: number | null;
  next_page: number | null;
};

export type { Audio, User, AudiosPage };
