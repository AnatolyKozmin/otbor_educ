import { createApp } from 'vue'
import WebApp from '@twa-dev/sdk'
import './style.css'
import App from './App.vue'

WebApp.ready()
WebApp.expand()

createApp(App).mount('#app')
