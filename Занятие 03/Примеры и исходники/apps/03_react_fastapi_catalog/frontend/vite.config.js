import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ mode }) => {
  const postgres = mode === 'postgres';
  const backendPort = postgres ? 8008 : 8000;
  const backend = `http://127.0.0.1:${backendPort}`;

  return {
    plugins: [react()],
    define: {
      __BACKEND_PORT__: backendPort,
    },
    server: {
      host: '127.0.0.1',
      port: postgres ? 5174 : 5173,
      strictPort: true,
      proxy: {
        '/api': backend,
        '/health': backend,
      },
    },
  };
});
