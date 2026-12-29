import http from "k6/http";
export const options = { vus: 50, duration: "2m" };
export default function () {
  http.get("http://host.docker.internal:8000/health");
}
