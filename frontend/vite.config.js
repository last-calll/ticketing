import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    // 1. Listen on all network interfaces (0.0.0.0) 
    // This allows the Docker container to be reachable from your host browser
    host: true,
    allowedHosts: true,

    // 2. Ensure Vite always uses this port
    port: 5173,
    strictPort: true,

    // 3. Enable Watch Polling (Crucial for Docker on Windows/macOS)
    // Docker file change events don't always trigger Vite's HMR 
    // unless you tell it to poll the filesystem.
    watch: {
      usePolling: true,
    },
  },
})
