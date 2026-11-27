-- Ejecutar como propietario desde la VPC, después de crear el rol LOGIN tecno_app.
-- Establecer su contraseña con \password tecno_app y guardarla en Secrets Manager fuera de Git.
GRANT CONNECT ON DATABASE tecno TO tecno_app;
GRANT USAGE ON SCHEMA public TO tecno_app;
GRANT SELECT ON sucursales, productos, usuarios, inventario, pedidos, detalle_pedido TO tecno_app;
GRANT INSERT ON usuarios, productos, inventario, movimientos_inventario, pedidos, detalle_pedido TO tecno_app;
GRANT SELECT ON movimientos_inventario TO tecno_app;
GRANT UPDATE (intentos_fallidos, bloqueado_hasta, rol, sucursal_id) ON usuarios TO tecno_app;
GRANT UPDATE (sku, nombre, descripcion, precio, categoria, activo, imagen_key, imagen_version) ON productos TO tecno_app;
GRANT UPDATE (existencia, actualizado_en) ON inventario TO tecno_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO tecno_app;
