import { createApp } from 'vue'
import { createPinia } from 'pinia'
import naive from 'naive-ui'
import App from './App.vue'
import router from './router'
import { installGlobalErrorCapture } from './support/feedbackNotifier'
import 'vfonts/FiraCode.css'
import 'vfonts/FiraSans.css'
import './style.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
app.use(naive)

// install global error capture
installGlobalErrorCapture(app)

app.mount('#app')
