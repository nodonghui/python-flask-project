const map = L.map('map').setView([37.39, 127.05], 11);

L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
  attribution: '© OpenStreetMap contributors'
}).addTo(map);

fetch('/api/roads')
  .then(res => res.json())
  .then(roads => {
    roads.forEach(r => {
      L.circleMarker([r.lat, r.lon], {
        radius: 10,
        color: '#2563eb',
        fillColor: '#3b82f6',
        fillOpacity: 0.8,
        weight: 2
      })
      .addTo(map)
      .bindPopup(`<b>${r.road_name}</b><br>${r.road_id}<br>📍 ${r.lat}, ${r.lon}`);
    });
  })
  .catch(err => console.error('도로 데이터 로딩 실패:', err));