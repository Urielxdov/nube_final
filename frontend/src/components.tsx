import { useState } from 'react'
import type { ReactNode } from 'react'
import { AudioLines, ChevronLeft, ChevronRight, HardDrive, Laptop, Monitor, Package, Router, Usb } from 'lucide-react'
import { Link } from 'react-router-dom'
import type { Branch, Page, Product } from './types'

export const categories = {
  'Cómputo': Laptop,
  Accesorios: Usb,
  Audio: AudioLines,
  Redes: Router,
  Almacenamiento: HardDrive,
  Monitores: Monitor,
}

export function CategoryIcon({ category, size }: { category: string; size?: number }) {
  const Icon = categories[category as keyof typeof categories] ?? Package
  return <Icon size={size ?? 22} strokeWidth={1.5} aria-hidden="true" />
}

export function ProductImage({ product }: { product: Product }) {
  const [failed, setFailed] = useState<string | null>(null)
  return <div className="product-image" data-category={product.categoria}>
    {product.imagen_url && failed !== product.imagen_url
      ? <img src={product.imagen_url} alt={product.nombre} loading="lazy" onError={() => setFailed(product.imagen_url)} />
      : <CategoryIcon category={product.categoria} size={68} />}
  </div>
}

export function Status({ error, loading, notice }: { error?: string | null; loading?: boolean; notice?: string | null }) {
  return <>
    {loading && <p className="message" role="status">Cargando…</p>}
    {error && <p className="message error" role="alert">{error}</p>}
    {notice && <p className="message success" role="status">{notice}</p>}
  </>
}

export function Heading({ title, description, children }: { title: string; description?: string; children?: ReactNode }) {
  return <div className="page-heading">
    <div><h1>{title}</h1>{description && <p>{description}</p>}</div>
    {children}
  </div>
}

export function Pagination<T>({ data, change }: { data?: Page<T>; change: (page: number) => void }) {
  if (!data || data.total <= data.limite) return null
  const last = Math.ceil(data.total / data.limite)
  return <nav className="pagination" aria-label="Paginación">
    <button className="button secondary" disabled={data.pagina <= 1} onClick={() => change(data.pagina - 1)}>
      <ChevronLeft size={17} /> Anterior
    </button>
    <span>Página {data.pagina} de {last}</span>
    <button className="button secondary" disabled={data.pagina >= last} onClick={() => change(data.pagina + 1)}>
      Siguiente <ChevronRight size={17} />
    </button>
  </nav>
}

export function BranchSelect({ branches, value, change, empty, disabled }: {
  branches?: Branch[]; value: string; change: (value: string) => void; empty: string; disabled?: boolean
}) {
  return <select value={value} onChange={event => change(event.target.value)} disabled={disabled}>
    <option value="">{empty}</option>
    {branches?.map(branch => <option key={branch.id} value={branch.id}>{branch.nombre}</option>)}
  </select>
}

export function Empty({ text, link, label }: { text: string; link?: string; label?: string }) {
  return <div className="empty"><Package aria-hidden="true" /><p>{text}</p>{link && <Link to={link}>{label}</Link>}</div>
}
