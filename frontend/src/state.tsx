import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { ApiError, errorMessage, request } from './http'
import type { CartItem, Product, Session } from './types'

type Store = {
  session: Session | null
  setSession: (session: Session | null) => void
  expired: boolean
  cart: CartItem[]
  setQuantity: (product: Product, quantity: number) => void
  clearCart: () => void
  api: <T>(path: string, options?: RequestInit) => Promise<T>
}

const State = createContext<Store | null>(null)

export function StoreProvider({ children }: { children: ReactNode }) {
  const [session, setCurrent] = useState<Session | null>(null)
  const [cart, setCart] = useState<CartItem[]>([])
  const [expired, setExpired] = useState(false)
  const setSession = useCallback((next: Session | null) => {
    setExpired(false)
    setCurrent(next)
  }, [])
  const api = useCallback(async <T,>(path: string, options?: RequestInit) => {
    try {
      return await request<T>(path, session?.token, options)
    } catch (error) {
      if (session && error instanceof ApiError && error.status === 401) {
        setCurrent(current => current?.token === session.token ? null : current)
        setExpired(true)
      }
      throw error
    }
  }, [session])

  function setQuantity(product: Product, quantity: number) {
    setCart(current => {
      if (quantity <= 0) return current.filter(item => item.product.id !== product.id)
      const item = { product, quantity: Math.min(quantity, 10000) }
      return current.some(line => line.product.id === product.id)
        ? current.map(line => line.product.id === product.id ? item : line)
        : current.length >= 100 ? current : [...current, item]
    })
  }

  return <State.Provider value={{ session, setSession, expired, cart, setQuantity, clearCart: () => setCart([]), api }}>
    {children}
  </State.Provider>
}

export function useStore() {
  const context = useContext(State)
  if (!context) throw new Error('StoreProvider requerido')
  return context
}

export function useResource<T>(path: string | null, revision = 0) {
  const { api } = useStore()
  const [result, setResult] = useState<{
    path: string; api: Store['api']; revision: number; data?: T; error?: string
  }>()
  useEffect(() => {
    if (!path) return
    const controller = new AbortController()
    api<T>(path, { signal: controller.signal })
      .then(data => { if (!controller.signal.aborted) setResult({ path, api, revision, data }) })
      .catch(error => { if (!controller.signal.aborted) setResult({ path, api, revision, error: errorMessage(error) }) })
    return () => controller.abort()
  }, [api, path, revision])
  const current = result && result.path === path && result.api === api && result.revision === revision ? result : null
  return { data: current?.data, error: current?.error, loading: !!path && !current }
}
