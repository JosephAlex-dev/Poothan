import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import { defineConfig } from 'vite'
import { VitePWA } from 'vite-plugin-pwa'

// https://vite.dev/config/
export default defineConfig({
  plugins: [
    react(), 
    tailwindcss(),
    VitePWA({
      registerType: 'autoUpdate',
      includeAssets: ['favicon.ico', 'favicon.png', 'apple-touch-icon.png', 'logo.png'],
      manifest: {
        name: 'POOTHAN — See Freshness. Predict Shelf Life',
        short_name: 'POOTHAN',
        description: 'Food Freshness and Shelf Life Prediction Web Application',
        theme_color: '#123D25',
        background_color: '#D8F9D6',
        display: 'standalone',
        display_override: ['window-controls-overlay', 'standalone', 'minimal-ui'],
        orientation: 'any',
        start_url: '/',
        scope: '/',
        icons: [
          {
            src: '/pwa-192x192.png',
            sizes: '192x192',
            type: 'image/png'
          },
          {
            src: '/pwa-512x512.png',
            sizes: '512x512',
            type: 'image/png'
          },
          {
            src: '/maskable-icon-512x512.png',
            sizes: '512x512',
            type: 'image/png',
            purpose: 'maskable'
          }
        ]
      },
      workbox: {
        globPatterns: ['**/*.{js,css,html,ico,png,svg,woff2,ttf}'],
        cleanupOutdatedCaches: true
      },
      devOptions: {
        enabled: false, // Disabled in dev mode to prevent Vite slowdowns and HMR conflicts!
        type: 'module'
      }
    })
  ],
  server: {
    watch: {
      ignored: [
        '**/dataset/**',
        '**/research_data/**',
        '**/App Logo/**',
        '**/POOTHAN_*/**',
        '**/backend/**',
        '**/*.pth',
        '**/*.db',
        '**/*.png',
        '**/*.jpg',
        '**/*.webp',
      ]
    }
  }
})
