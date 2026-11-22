import { ArrowDown, ArrowLeft, ArrowRight, MapPin, Search, ShoppingBag, X } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { Link, useParams, useSearchParams } from 'react-router-dom'
import { CategoryIcon, Empty, Pagination, ProductImage, Status } from './components'
import { mxn, positivePage } from './format'
import { query } from './http'
import { useResource, useStore } from './state'
import type { Branch, Page, Product, Stock } from './types'

export function Catalog() {
  const [params, setParams] = useSearchParams()
  const buscar = params.get('buscar') ?? ''
  const categoria = params.get('categoria') ?? ''
  const pagina = positivePage(params.get('pagina'))
  const products = useResource<Page<Product>>('/productos' + query({ buscar, categoria, pagina, limite: 12 }))
  const categories = useResource<string[]>('/productos/categorias')
  const branches = useResource<Branch[]>('/sucursales')
  function apply(values: { buscar?: string; categoria?: string; pagina?: number }) {
    setParams(query({ buscar, categoria, ...values }))
  }
  function search(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const text = String(new FormData(event.currentTarget).get('search') ?? '').trim()
    apply({ buscar: text })
  }

  return <>
    <section className="hero">
      <div className="hero-copy">
        <h1>Tecnología para<br />tu día a día.</h1>
        <p>Equipos y accesorios para trabajar, estudiar y conectar. Consulta existencias y elige tu sucursal.</p>
        <a className="button lime" href="#productos">Explorar catálogo <ArrowDown size={17} /></a>
      </div>
      <div className="hero-art" aria-hidden="true" />
      {branches.data && <div className="branches-note"><MapPin size={16} /> {branches.data.length} sucursales</div>}
    </section>
    <section className="catalog-section" id="productos" aria-labelledby="catalog-title">
      <div className="section-heading"><div><h2 id="catalog-title">Explora el catálogo</h2>
        <p>{products.data ? `${products.data.total} productos · precios en MXN` : 'Precios en MXN'}</p></div>
        <form key={buscar} className="search-form" role="search" onSubmit={search}>
          <label className="sr-only" htmlFor="catalog-search">Buscar productos</label>
          <Search size={19} aria-hidden="true" />
          <input id="catalog-search" name="search" type="search" defaultValue={buscar} maxLength={120}
            placeholder="Busca por nombre o SKU" />
          <button className="button primary">Buscar</button>
        </form>
      </div>
      <div className="pills" aria-label="Categorías">
        <button type="button" aria-pressed={!categoria} onClick={() => apply({ categoria: '' })}>Todas</button>
        {categories.data?.map(name => <button type="button" aria-pressed={categoria === name}
          onClick={() => apply({ categoria: name })} key={name}><CategoryIcon category={name} size={17} />{name}</button>)}
      </div>
      {buscar && <button className="text-button search-filter" onClick={() => apply({ buscar: '' })}>Quitar búsqueda <X size={16} /></button>}
      <Status loading={products.loading} error={products.error ?? categories.error} />
      {products.data && (products.data.items.length ? <div className="product-grid">
        {products.data.items.map(product => <article className="product-card" key={product.id}>
          <Link tabIndex={-1} aria-hidden="true" to={`/productos/${product.id}`}><ProductImage product={product} /></Link>
          <div className="product-card-content">
            <span className="product-category">{product.categoria}</span>
            <h3><Link to={`/productos/${product.id}`}>{product.nombre}</Link></h3>
            <div className="price-row"><strong>{mxn(product.precio)}</strong>
              <Link className="icon-button" to={`/productos/${product.id}`}
                aria-label={`Ver existencias de ${product.nombre}`}><ArrowRight size={19} /></Link>
            </div>
          </div>
        </article>)}
      </div> : <Empty text="No hay productos con estos filtros." />)}
      <Pagination data={products.data} change={next => { apply({ pagina: next }); document.getElementById('productos')?.scrollIntoView() }} />
    </section>
  </>
}

export function ProductDetail() {
  const { id } = useParams()
  const product = useResource<Product>(`/productos/${id}`)
  const stocks = useResource<Page<Stock>>('/inventario' + query({ producto_id: id }))
  const { session, cart, setQuantity } = useStore()
  const role = session?.user.rol
  const [notice, setNotice] = useState('')
  const purchasable = stocks.data?.items.some(s => s.existencia > 0 && (role !== 'vendedor' || s.sucursal_id === session?.user.sucursal_id))
  const allowed = !role || role === 'cliente' || role === 'vendedor'
  const item = cart.find(line => line.product.id === product.data?.id)
  return <>
    <Link className="back-link" to="/"><ArrowLeft size={17} /> Catálogo</Link>
    <Status loading={product.loading} error={product.error} />
    {product.data && <div className="product-detail">
      <ProductImage product={product.data} />
      <section className="panel">
        <span className="product-category">{product.data.categoria} · {product.data.sku}</span>
        <h1>{product.data.nombre}</h1>
        <p>{product.data.descripcion}</p>
        <p className="detail-price">{mxn(product.data.precio)} <small>MXN</small></p>
        <h2>Disponibilidad por sucursal</h2>
        <Status loading={stocks.loading} error={stocks.error} />
        {stocks.data?.items.map(stock => <div className="stock-line" key={stock.sucursal_id}>
          <span><MapPin size={16} /> {stock.sucursal}</span>
          <span className={stock.existencia ? 'stock-pill' : 'stock-pill depleted'}>
            {stock.existencia ? `${stock.existencia} disponibles` : 'Agotado'}
          </span>
        </div>)}
        {allowed && <div className="button-row">
          <button className="button primary" disabled={!purchasable || (item?.quantity ?? 0) >= 10000 || (!item && cart.length >= 100)}
            onClick={() => {
              if (!product.data) return
              setQuantity(product.data, (item?.quantity ?? 0) + 1)
              setNotice('Producto agregado al carrito.')
            }}><ShoppingBag size={18} /> Agregar al carrito</button>
          {item && <Link className="button secondary" to="/carrito">Ver carrito</Link>}
        </div>}
        <Status notice={notice} />
      </section>
    </div>}
  </>
}
