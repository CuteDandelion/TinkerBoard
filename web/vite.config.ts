import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'

const FOSSFLOW_BUNDLE = /[\\/]fossflow[\\/]dist[\\/]index\.js$/
const FOSSFLOW_TOOLTIP_CHILDREN =
  'children:[t.cloneElement(te,Ie),(0,e.jsx)(Fe,(0,i.A)({as:'
const KEYED_FOSSFLOW_TOOLTIP_CHILDREN =
  'children:[t.cloneElement(te,(0,i.A)({},Ie,{key:"tooltip-trigger"})),(0,e.jsx)(Fe,(0,i.A)({key:"tooltip-popper",as:'

function patchFossflowTooltipChildren(source: string): string {
  // fossflow 1.0.5 bundles Tooltip siblings as a dynamic array without keys.
  // Patch at the dependency boundary until upstream ships keyed children.
  const patched = source.replace(
    FOSSFLOW_TOOLTIP_CHILDREN,
    KEYED_FOSSFLOW_TOOLTIP_CHILDREN,
  )
  if (patched === source) {
    throw new Error('FossFLOW tooltip key patch no longer matches the installed bundle')
  }
  return patched
}

function fossflowTooltipKeysPlugin(): Plugin {
  return {
    name: 'patch-fossflow-tooltip-keys',
    enforce: 'pre',
    transform(source, id) {
      if (!FOSSFLOW_BUNDLE.test(id)) {
        return null
      }
      return { code: patchFossflowTooltipChildren(source), map: null }
    },
  }
}

export default defineConfig({
  plugins: [
    fossflowTooltipKeysPlugin(),
    react(),
  ],
  optimizeDeps: {
    include: [
      'fossflow',
      '@emotion/react',
      '@emotion/styled',
      '@mui/material',
      '@mui/icons-material',
    ],
    rolldownOptions: {
      plugins: [fossflowTooltipKeysPlugin()],
    },
  },
  server: {
    proxy: {
      '/api': {
        target: process.env.API_PROXY_TARGET || 'http://127.0.0.1:8000',
        changeOrigin: true,
        timeout: 0,
        proxyTimeout: 0,
      },
    },
  },
})
