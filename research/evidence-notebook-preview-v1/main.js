import {createSSRApp} from 'vue'
import App from './App.vue'
import 'vitepress/dist/client/theme-default/styles/vars.css'
import 'vitepress/dist/client/theme-default/styles/base.css'
import 'vitepress/dist/client/theme-default/styles/components/vp-doc.css'
import '../../docs/.vitepress/theme/style.css'
createSSRApp(App).mount('#app')
