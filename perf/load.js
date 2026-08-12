import http from 'k6/http';
import { check, sleep } from 'k6';

export const options = {
  vus: 5,
  duration: '30s',
  thresholds: { http_req_duration: ['p(95)<800'], http_req_failed: ['rate<0.01'] },
};

export default function () {
  const base = __ENV.API_BASE_URL || 'https://jsonplaceholder.typicode.com';
  check(http.get(`${base}/posts/1`), { 'status 200': (r) => r.status === 200 });
  sleep(1);
}
