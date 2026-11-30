import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' so the static build works from any folder (npm run preview, or opened from a file server).
export default defineConfig({
  base: './',
  plugins: [react()],
  build: { chunkSizeWarningLimit: 1000 },
});
