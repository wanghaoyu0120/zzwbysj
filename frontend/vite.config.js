import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import path from 'path'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': path.resolve(__dirname, 'src')
    }
  },
  server: {
    port: 3000,        // 前端开发服务器端口
    proxy: {
      // 所有/api开头的请求代理到后端5000端口
      '/api': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        cookieDomainRewrite: ''
      },
      // 静态资源（视频等）代理到后端
      '/static': {
        target: 'http://localhost:5000',
        changeOrigin: true,
        cookieDomainRewrite: ''
      }
    }
  },
  build: {
    // 构建输出到backend/dist，让后端直接托管前端
    outDir: '../backend/dist',
    emptyOutDir: true
  }
})
