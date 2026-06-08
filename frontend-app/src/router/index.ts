import { createRouter, createWebHistory } from 'vue-router'
import KnowledgePoints from '@/views/KnowledgePoints.vue'
import WrongQuestions from '@/views/WrongQuestions.vue'
import DailyTasks from '@/views/DailyTasks.vue'
import DailyLog from '@/views/DailyLog.vue'
import WeeklySummary from '@/views/WeeklySummary.vue'
import Subjects from '@/views/Subjects.vue'
import Books from '@/views/Books.vue'
import ErrorTypes from '@/views/ErrorTypes.vue'
import Skills from '@/views/Skills.vue'
import BoardView from '@/views/BoardView.vue'
import MobileEditor from '@/views/MobileEditor.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/daily-log' },
    {
      path: '/mobile-editor',
      name: 'MobileEditor',
      component: MobileEditor,
    },
    {
      path: '/knowledge-points',
      name: 'KnowledgePoints',
      component: KnowledgePoints,
    },
    {
      path: '/wrong-questions',
      name: 'WrongQuestions',
      component: WrongQuestions,
    },
    {
      path: '/daily-tasks',
      name: 'DailyTasks',
      component: DailyTasks,
    },
    {
      path: '/daily-log',
      name: 'DailyLog',
      component: DailyLog,
    },
    {
      path: '/weekly-summary',
      name: 'WeeklySummary',
      component: WeeklySummary,
    },
    {
      path: '/subjects',
      name: 'Subjects',
      component: Subjects,
    },
    {
      path: '/books',
      name: 'Books',
      component: Books,
    },
    {
      path: '/error-types',
      name: 'ErrorTypes',
      component: ErrorTypes,
    },
    {
      path: '/skills',
      name: 'Skills',
      component: Skills,
    },
    {
      path: '/board',
      name: 'BoardView',
      component: BoardView,
    },
  ],
})

export default router
