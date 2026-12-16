import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'
import { AuthProvider } from './auth'
import App from './App'
import './styles.css'

class AppErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { error: null }
  }

  static getDerivedStateFromError(error) {
    return { error }
  }

  componentDidCatch(error, info) {
    console.error('GreenTrack render error:', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return <main className="grid min-h-screen place-items-center bg-[#f7f9f6] p-6"><section role="alert" className="w-full max-w-lg rounded-2xl border border-red-100 bg-white p-7 shadow-card"><h1 className="text-xl font-bold text-[#23372b]">This page could not be displayed</h1><p className="mt-2 text-sm leading-6 text-[#78847b]">A display error occurred after sign-in. Reload the page to try again. If it continues, share this error with support:</p><pre className="mt-4 overflow-auto rounded-xl bg-red-50 p-3 text-xs text-red-800">{this.state.error.message}</pre><button onClick={() => window.location.reload()} className="mt-5 rounded-xl bg-forest-800 px-4 py-2.5 text-sm font-semibold text-white">Reload GreenTrack</button></section></main>
    }
    return this.props.children
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode><AppErrorBoundary><BrowserRouter basename={import.meta.env.BASE_URL}><AuthProvider><App /></AuthProvider></BrowserRouter></AppErrorBoundary></React.StrictMode>,
)
