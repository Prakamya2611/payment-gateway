$tag = Get-Date -Format "MMddHHmmss"
docker compose down
docker build -t payment-gateway-payment-service:$tag payment-service
docker build -t payment-gateway-mock-bank:$tag mock-bank
if (-not (kubectl get secret db-secret --ignore-not-found)) {
  kubectl create secret generic db-secret --from-literal=password=learning123
}
(Get-Content k8s\app.yaml) -replace ':TAG', ":$tag" | kubectl apply -f -
kubectl rollout status deployment/payment-service --timeout=180s
kubectl get pods
