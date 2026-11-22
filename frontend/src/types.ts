export type Role = 'cliente' | 'vendedor' | 'almacenista' | 'admin' | 'gerencia'
export type User = { id: number; nombre: string; correo: string; rol: Role; sucursal_id: number | null }
export type Session = { token: string; user: User }
export type Page<T> = { items: T[]; total: number; pagina: number; limite: number }
export type ProductFields = { sku: string; nombre: string; descripcion: string; precio: string; categoria: string }
export type Product = ProductFields & { id: number; activo: boolean; imagen_url: string | null }
export type Branch = { id: number; nombre: string; ciudad: string }
export type Stock = {
  producto_id: number; producto: string; sucursal_id: number; sucursal: string
  existencia: number; actualizado_en: string
}
export type Order = {
  id: number; usuario_id: number; sucursal_id: number; total: string; estado: string; creado_en: string
  detalle: { producto_id: number; cantidad: number; precio_unitario: string }[]
}
export type Summary = {
  ventas_diarias: { fecha: string; total: string }[]
  ventas_sucursal: { sucursal: string; total: string }[]
  top_productos: { producto_id: number; producto: string; unidades: number }[]
  stock_bajo: Stock[]
  total_stock_bajo: number
}
export type Upload = { url: string; campos: Record<string, string>; confirmacion: string; max_bytes: number }
export type CartItem = { product: Product; quantity: number }
