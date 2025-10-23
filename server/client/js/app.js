import { getForecast } from './api.js';

const { createApp } = Vue;

createApp({
  data() {
    return {
      city: '',
      loading: false,
      error: '',
      data: null
    }
  },
  methods: {
    async search() {
      this.error = '';
      this.data = null;
      this.loading = true;
      try {
        this.data = await getForecast(this.city);
      } catch (e) {
        this.error = e.message;
      } finally {
        this.loading = false;
      }
    }
  }
}).mount('#app');
