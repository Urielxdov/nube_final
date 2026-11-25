function handler(event) {
  var request = event.request;
  if (/^\/(?:acceso|inventario|carrito|privacidad|tablero|pedidos(?:\/[0-9]+)?|productos\/[0-9]+|admin\/(?:productos|usuarios))\/?$/.test(request.uri)) {
    request.uri = "/index.html";
  }
  return request;
}
