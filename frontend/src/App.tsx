import Cookbook from './pages/Cookbook'
import Home from './pages/Home'
import Processing from './pages/Processing'
import RecipePage from './pages/RecipePage'
import { useRoute } from './router'

export default function App() {
  const [page, id, sub] = useRoute()
  let body
  if (page === 'job' && id) body = <Processing jobId={id} />
  else if (page === 'recipe' && id) body = <RecipePage key={id} id={id} tab={sub === 'ask' ? 'ask' : 'card'} />
  else if (page === 'cookbook') body = <Cookbook />
  else body = <Home />
  return (
    <div className="min-h-screen">
      <header className="bg-haldi-700 text-white">
        <div className="mx-auto flex max-w-3xl items-center gap-3 px-4 py-3">
          <a href="#/" className="text-xl font-bold">
            Andaaz Se
          </a>
          <span className="hidden text-sm opacity-80 sm:inline">Dadi ka andaaz, ab har kisi ke liye</span>
          <a href="#/cookbook" className="ml-auto text-sm underline">
            Cookbook
          </a>
        </div>
      </header>
      <main className={`mx-auto px-4 py-6 ${page === 'recipe' ? 'max-w-6xl' : 'max-w-3xl'}`}>{body}</main>
      <footer className="pb-8 text-center text-xs text-stone-500">
        Built with Strands Agents, the open-source agent framework from AWS.
      </footer>
    </div>
  )
}
