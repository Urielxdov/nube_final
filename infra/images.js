function handler(event) {
  var request = event.request;
  var match = request.uri.match(/^\/imagenes\/([0-9a-f]{32}-[0-9a-f]{24}\.webp)$/);
  if (!match) return { statusCode: 404, statusDescription: "Not Found" };
  request.uri = "/productos/miniaturas/" + match[1];
  return request;
}
