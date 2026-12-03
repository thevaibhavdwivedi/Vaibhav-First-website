import { useEffect, useState } from 'react'
import { Link, Route, Routes, useNavigate } from 'react-router-dom'
import { ArrowRight, Check, ChevronDown, Clock3, Heart, Leaf, MapPin, Menu, Plus, Search, ShieldCheck, ShoppingBasket, ShoppingCart, Sparkles, Truck, UserRound, X } from 'lucide-react'
import { api, clearSession, getStoredUser, getToken, saveSession } from './services/api.js'

const categoryIcons = { 'fresh produce': '🥬', 'dairy & eggs': '🥛', bakery: '🍞', pantry: '🥣', 'home & personal care': '🧴', snacks: '🍫' }
const productIcons = [['mango', '🥭'], ['avocado', '🥑'], ['strawberr', '🍓'], ['spinach', '🥬'], ['egg', '🥚'], ['milk', '🥛'], ['sourdough', '🍞'], ['rice', '🍚'], ['dish wash', '🧴'], ['chocolate', '🍫']]
const colors = ['peach', 'mint', 'pink', 'lime']
const presentProduct = (product, index) => {
  const name = product.name.toLowerCase()
  const category = product.category_name.toLowerCase()
  return {
    ...product,
    detail: `${product.description || 'Fresh everyday favourite'} · ${product.unit}`,
    price: Number(product.current_price),
    old: Number(product.price) > Number(product.current_price) ? Number(product.price) : null,
    emoji: productIcons.find(([key]) => name.includes(key))?.[1] || categoryIcons[category] || '🛍️',
    color: colors[index % colors.length],
    tag: product.stock_quantity > 0 ? 'In stock' : 'Sold out',
  }
}

function Header({ count, search, setSearch, user, onLogout }) {
  const [menuOpen, setMenuOpen] = useState(false)
  return <>
    <div className="topline"><Sparkles size={13} /> A little more joy in every basket <span> · </span> Free delivery on your first order</div>
    <header className="header wrap">
      <button className="icon-button mobile-menu" aria-label="Open menu" onClick={() => setMenuOpen(!menuOpen)}>{menuOpen ? <X /> : <Menu />}</button>
      <Link to="/" className="brand"><span className="brand-mark"><ShoppingBasket size={21} /></span><span>daily<span className="brand-light">basket</span><small>GOOD FOOD, GOOD MOOD</small></span></Link>
      <button className="delivery"><span className="delivery-pin"><MapPin size={17} /></span><span><small>DELIVERING TO</small><b>Indiranagar, Bengaluru <ChevronDown size={13} /></b></span></button>
      <label className="search"><Search size={18} /><input value={search} onChange={e => setSearch(e.target.value)} placeholder="Find your everyday favourites..." /><kbd>⌘ K</kbd></label>
      <Link className="header-link account" to={user ? '/' : '/login'}><UserRound size={19} /><span>{user?.full_name?.split(' ')[0] || 'Account'}</span></Link>
      {user && <button className="logout-link" onClick={onLogout}>Log out</button>}
      <button className="cart-button" onClick={() => document.getElementById('basket')?.scrollIntoView({ behavior: 'smooth' })}><ShoppingCart size={19} /><span>Basket</span><b>{count}</b></button>
    </header>
    <nav className={`nav ${menuOpen ? 'nav-open' : ''}`}><div className="wrap nav-inner"><Link to="/">Shop all</Link><a href="#categories">Fruits & vegetables</a><a href="#categories">Dairy & bakery</a><a href="#categories">Pantry staples</a><a href="#categories">Home & personal care</a><a href="#offers" className="nav-offer">Offers <span>✳</span></a><div className="nav-note"><Clock3 size={14} /> Fresh arrivals every morning</div></div></nav>
  </>
}

function ProductCard({ product, add }) {
  return <article className="product-card"><div className={`product-art ${product.color}`}><span className="product-tag">{product.tag}</span><span className="product-emoji">{product.emoji}</span><button className="heart" aria-label={`Save ${product.name}`}><Heart size={17} /></button></div><div className="product-info"><p className="product-detail">{product.detail}</p><h3>{product.name}</h3><div className="price-row"><span className="price">₹{product.price}</span>{product.old && <del>₹{product.old}</del>}<button onClick={() => add(product)} className="add-button" disabled={!product.stock_quantity}><Plus size={16} /> ADD</button></div></div></article>
}

function Home({ products, categories, selectedCategory, onSelectCategory, basket, addProduct, notice, loading, user }) {
  const count = basket.items.reduce((total, item) => total + item.quantity, 0)
  return <main>
    <section className="hero wrap"><div className="hero-copy"><div className="eyebrow"><span></span> YOUR NEIGHBOURHOOD MARKET, ONLINE</div><h1>Good food.<br /><em>Good days.</em></h1><p>Thoughtfully picked groceries, from the people who grow them to your kitchen table.</p><a className="primary-button" href="#fresh-picks">Shop fresh picks <ArrowRight size={17} /></a><div className="hero-trust"><span><Check size={14} /> Handpicked daily</span><span><Check size={14} /> Always fair prices</span></div></div><div className="hero-visual"><div className="hero-sun"></div><div className="hero-note"><span>✳</span> fresh looks good on you</div><div className="hero-produce">🍊<span>🥑</span>🍋<br /><span>🥬</span>🍓<span>🍐</span></div><div className="hero-bag"><span>THE GOOD<br />STUFF INSIDE</span><div>🥕🥬<br />🍋🍐</div></div><div className="hero-sticker">FRESH<br /><b>DAILY</b><span>✳</span></div><div className="hero-caption"><Leaf size={14} /> Straight from the farm</div></div></section>
    <section className="benefits"><div className="wrap benefit-row"><div><span className="benefit-icon"><Truck /></span><span><b>At your door in 30 mins</b><small>Because dinner can't wait</small></span></div><div><span className="benefit-icon yellow"><Leaf /></span><span><b>Freshness, always</b><small>Quality you can taste</small></span></div><div><span className="benefit-icon pink-icon"><ShieldCheck /></span><span><b>Kind to your pocket</b><small>Little prices. Lovely value.</small></span></div><div className="benefit-rating"><b>★★★★★</b><span>Loved by 20,000+ homes</span></div></div></section>
    <section className="categories wrap" id="categories"><div className="section-heading"><div><div className="eyebrow">A LITTLE BIT OF EVERYTHING</div><h2>What are you <em>craving?</em></h2></div><button className="text-button" onClick={() => onSelectCategory('')}>See all categories <ArrowRight size={16} /></button></div><div className="category-row">{categories.map((category, i) => <button className={`category ${selectedCategory === category.slug ? 'category-selected' : ''}`} onClick={() => onSelectCategory(selectedCategory === category.slug ? '' : category.slug)} key={category.id}><span className={`category-icon cat-${i % 6}`}>{categoryIcons[category.name.toLowerCase()] || '🛍️'}</span><b>{category.name}</b><small>Explore <ArrowRight size={12} /></small></button>)}</div></section>
    <section className="fresh-section" id="fresh-picks"><div className="wrap"><div className="section-heading"><div><div className="eyebrow"><span className="eyebrow-star">✳</span> JUST PICKED FOR YOU</div><h2>Fresh picks, <em>happy prices.</em></h2></div><button className="text-button" onClick={() => onSelectCategory('')}>View all <ArrowRight size={16} /></button></div>{notice && <p className="api-notice">{notice}</p>}{loading ? <p className="empty-search">Picking today's fresh arrivals…</p> : products.length ? <div className="product-grid">{products.map((p, i) => <ProductCard key={p.id} product={presentProduct(p, i)} add={addProduct} />)}</div> : <p className="empty-search">No products found. Try another search or category.</p>}<div className="farm-banner" id="offers"><div className="farm-emoji">🌻</div><span><b>A good deal, growing.</b><small>Save 15% on your first basket with <strong>GOODDAY15</strong></small></span><a href="#fresh-picks">Pick your favourites <ArrowRight size={15} /></a></div></div></section>
    <section className="basket-preview wrap" id="basket"><div><ShoppingBasket size={20} /><b>Your basket</b><span>{count} {count === 1 ? 'lovely thing' : 'lovely things'}</span></div><div className="basket-items">{count ? basket.items.map(item => <span key={item.id}>{presentProduct(item.product, 0).emoji} {item.product.name} × {item.quantity}</span>) : <span>{user ? 'Your next favourite is just around the corner.' : 'Log in to keep your basket saved.'}</span>}</div></section>
    <footer><div className="wrap footer-inner"><Link to="/" className="brand"><span className="brand-mark"><ShoppingBasket size={20} /></span><span>daily<span className="brand-light">basket</span><small>GOOD FOOD, GOOD MOOD</small></span></Link><span>Better groceries, brighter days. Made with care in Bengaluru.</span><span>© 2025 Daily Basket</span></div></footer>
  </main>
}

function AuthPage({ mode, onAuth }) {
  const login = mode === 'login'
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)
  async function submit(event) {
    event.preventDefault(); setError(''); setSubmitting(true)
    const fields = new FormData(event.currentTarget)
    try {
      const result = await api(login ? '/auth/login/' : '/auth/register/', {
        method: 'POST', body: JSON.stringify({
          email: fields.get('email'), password: fields.get('password'),
          ...(!login ? { full_name: fields.get('full_name') } : {}),
        }),
      })
      saveSession(result); onAuth(result); navigate('/')
    } catch (exception) { setError(exception.message) } finally { setSubmitting(false) }
  }
  return <main className="auth-wrap"><div className="auth-card"><Link to="/" className="auth-back">← Back to the good stuff</Link><div className="auth-mark">🥬</div><div className="eyebrow">{login ? 'WELCOME BACK' : 'A FRESH START'}</div><h1>{login ? 'Lovely to see you.' : 'Come on in.'}</h1><p>{login ? 'Your everyday favourites are waiting.' : 'Create an account and let the good groceries roll.'}</p><form onSubmit={submit}>
      {!login && <label>Your name<input name="full_name" required placeholder="e.g. Anaya Sharma" /></label>}<label>Email address<input name="email" type="email" required placeholder="you@example.com" /></label><label>Password<input name="password" type="password" required minLength="8" placeholder="At least 8 characters" /></label>{error && <p className="form-error">{error}</p>}<button className="primary-button auth-submit" type="submit" disabled={submitting}>{submitting ? 'One moment…' : login ? 'Log in' : 'Create account'} <ArrowRight size={17} /></button></form><div className="auth-switch">{login ? 'New around here?' : 'Already have an account?'} <Link to={login ? '/register' : '/login'}>{login ? 'Create an account' : 'Log in'}</Link></div><small className="auth-note"><ShieldCheck size={14} /> Your details stay safe with us.</small></div></main>
}

export default function App() {
  const [search, setSearch] = useState('')
  const [category, setCategory] = useState('')
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [basket, setBasket] = useState({ items: [], subtotal: '0.00' })
  const [user, setUser] = useState(getStoredUser)
  const [token, setToken] = useState(getToken)
  const [notice, setNotice] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => { api('/categories/').then(setCategories).catch(error => setNotice(error.message)) }, [])
  useEffect(() => {
    const params = new URLSearchParams()
    if (search) params.set('search', search)
    if (category) params.set('category', category)
    setLoading(true)
    api(`/products/${params.size ? `?${params}` : ''}`).then(setProducts).catch(error => setNotice(error.message)).finally(() => setLoading(false))
  }, [search, category])
  useEffect(() => {
    if (token) api('/cart/').then(setBasket).catch(error => setNotice(error.message))
    else setBasket({ items: [], subtotal: '0.00' })
  }, [token])

  async function addProduct(product) {
    setNotice('')
    if (!token) { setNotice('Log in to add products to your saved basket.'); return }
    try { setBasket(await api('/cart/', { method: 'POST', body: JSON.stringify({ product_id: product.id, quantity: 1 }) })) }
    catch (error) { setNotice(error.message) }
  }
  async function logout() {
    try { await api('/auth/logout/', { method: 'POST' }) } catch { /* clear local session even if the API is unavailable */ }
    clearSession(); setToken(null); setUser(null)
  }
  function authenticated(session) { setToken(session.token); setUser(session.user) }
  const home = <Home products={products} categories={categories} selectedCategory={category} onSelectCategory={setCategory} basket={basket} addProduct={addProduct} notice={notice} loading={loading} user={user} />
  return <><Header count={basket.items.reduce((sum, item) => sum + item.quantity, 0)} search={search} setSearch={setSearch} user={user} onLogout={logout} /><Routes><Route path="/" element={home} /><Route path="/login" element={<AuthPage mode="login" onAuth={authenticated} />} /><Route path="/register" element={<AuthPage mode="register" onAuth={authenticated} />} /><Route path="*" element={home} /></Routes></>
}
