import { getForecast } from './api.js';

const { createApp } = Vue;

async function postJSON(url, body) {
  const res = await fetch(url, {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify(body)
  });
  if (!res.ok) {
    const err = await res.json().catch(()=>({}));
    throw new Error(err.error || `Request failed (${res.status})`);
  }
  return res.json();
}

createApp({
  data() {
    return {
      city: '',
      // unified loading + error state
      allLoading: false,
      error: '',            

      // weather
      data: null,

      // packing assistant
      prefs: {
        tripLengthDays: 3,
        activities: [],
        tempSensitivity: 'normal', 
        carryOnOnly: false,
        healthConditions: [],
        notes: ''
      },
      packing: null
    }
  },
  methods: {
    // oneclick - fetch forecast + packing list
    async runAll() {
      this.error = '';
      this.data = null;
      this.packing = null;
      this.allLoading = true;

      try {
        const [forecastRes, packingRes] = await Promise.allSettled([
          getForecast(this.city),
          postJSON('/api/packing', {
            city: this.city,
            preferences: this.prefs
          })
        ]);

        // handle forecast result
        if (forecastRes.status === 'fulfilled') {
          this.data = forecastRes.value;
        } else {
          this.error = `Forecast error: ${forecastRes.reason?.message || 'failed to fetch'}`;
        }

        // handle packing result
        if (packingRes.status === 'fulfilled') {
          this.packing = packingRes.value;
        } else {
          this.error = this.error
            ? `${this.error} | Packing error: ${packingRes.reason?.message || 'failed to generate'}`
            : `Packing error: ${packingRes.reason?.message || 'failed to generate'}`;
        }

        // if both failed, keep error. if at least one succeeded, still show what we have
      } finally {
        this.allLoading = false;
      }
    },

    // keep activity toggler used by the chips UI
    toggleActivity(a) {
      const i = this.prefs.activities.indexOf(a);
      if (i === -1) this.prefs.activities.push(a);
      else this.prefs.activities.splice(i,1);
    },

    // CSV export for packing list
    exportCSV() {
      if (!this.packing) return;
      const rows = [["Category","Item","Quantity","Reason"]];
      for (const cat of this.packing.categories || []) {
        for (const it of cat.items) {
          rows.push([cat.name, it.name, it.quantity, it.reason]);
        }
      }
      const csv = rows.map(r => r.map(x => `"${String(x).replace(/"/g,'""')}"`).join(",")).join("\n");
      const blob = new Blob([csv], {type: "text/csv;charset=utf-8;"});
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url; a.download = `packing_${(this.city||'trip').replace(/\s+/g,'_')}.csv`;
      a.click(); URL.revokeObjectURL(url);
    },

    // print-to-PDF
    printPDF() {
      if (!this.packing) return;
      const w = window.open('', '_blank');
      const styles = `
        <style>
          body{font-family:system-ui, sans-serif; padding:24px;}
          h1,h2{margin:0 0 8px}
          table{border-collapse:collapse; width:100%;}
          th,td{border:1px solid #ddd; padding:8px; text-align:left;}
          th{background:#f5f5f5;}
        </style>`;
      let html = `<h1>Packing List — ${this.city}</h1>`;
      html += `<p><strong>Trip Length:</strong> ${this.prefs.tripLengthDays} days | <strong>Carry-on only:</strong> ${this.prefs.carryOnOnly}</p>`;
      for (const cat of this.packing.categories || []) {
        html += `<h2>${cat.name}</h2><table><thead><tr><th>Item</th><th>Qty</th><th>Reason</th></tr></thead><tbody>`;
        for (const it of cat.items) {
          html += `<tr><td>${it.name}</td><td>${it.quantity}</td><td>${it.reason}</td></tr>`;
        }
        html += `</tbody></table>`;
      }
      w.document.write(styles + html);
      w.document.close();
      w.focus();
      w.print();
      w.close();
    }
  }
}).mount('#app');
