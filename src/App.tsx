// ============================================================
// POOTHAN — Master Router Architecture
// Splits into Public Marketing Website (Keyvo Mint Editorial)
// and SaaS Application Workspace (Dark Forest-Green Sidebar)
// ============================================================
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AppProvider } from './context/AppContext'

// Layouts
import { MarketingLayout } from './components/layout/MarketingLayout'
import { AppWorkspaceLayout } from './components/layout/AppWorkspaceLayout'

// Public Marketing Pages
import Home from './pages/Home'
import ProductPage from './pages/marketing/ProductPage'
import HowItWorksPage from './pages/marketing/HowItWorksPage'
import ResearchPage from './pages/marketing/ResearchPage'
import AboutPage from './pages/marketing/AboutPage'
import PrivacyPage from './pages/marketing/PrivacyPage'

// Workspace Pages
import MyFood from './pages/workspace/MyFood'
import Analyze from './pages/Analyze'
import Results from './pages/Results'
import Settings from './pages/Settings'
import FeedbackHub from './pages/workspace/FeedbackHub'

export default function App() {
  return (
    <AppProvider>
      <BrowserRouter>
        <Routes>
          {/* ========================================================
              PUBLIC MARKETING PAGES (Mint Outer Frame + Editorial Canvas)
              ======================================================== */}
          <Route
            path="/"
            element={
              <MarketingLayout>
                <Home />
              </MarketingLayout>
            }
          />
          <Route
            path="/product"
            element={
              <MarketingLayout>
                <ProductPage />
              </MarketingLayout>
            }
          />
          <Route
            path="/how-it-works"
            element={
              <MarketingLayout>
                <HowItWorksPage />
              </MarketingLayout>
            }
          />
          <Route
            path="/research"
            element={
              <MarketingLayout>
                <ResearchPage />
              </MarketingLayout>
            }
          />
          <Route
            path="/about"
            element={
              <MarketingLayout>
                <AboutPage />
              </MarketingLayout>
            }
          />
          <Route
            path="/privacy"
            element={
              <MarketingLayout>
                <PrivacyPage />
              </MarketingLayout>
            }
          />

          {/* ========================================================
              SAAS APPLICATION WORKSPACE (Forest-Green Sidebar - Screenshot 5)
              ======================================================== */}
          <Route
            path="/app"
            element={
              <AppWorkspaceLayout>
                <MyFood />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/app/food"
            element={
              <AppWorkspaceLayout>
                <MyFood />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/app/analyze"
            element={
              <AppWorkspaceLayout>
                <Analyze />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/app/results"
            element={
              <AppWorkspaceLayout>
                <Results />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/app/feedback"
            element={
              <AppWorkspaceLayout>
                <FeedbackHub />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/app/suggestions"
            element={
              <AppWorkspaceLayout>
                <FeedbackHub />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/app/settings"
            element={
              <AppWorkspaceLayout>
                <Settings />
              </AppWorkspaceLayout>
            }
          />

          {/* ========================================================
              BACKWARD COMPATIBILITY ALIASES
              Direct old bookmarks/links cleanly to Workspace
              ======================================================== */}
          <Route
            path="/analyze"
            element={
              <AppWorkspaceLayout>
                <Analyze />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/results"
            element={
              <AppWorkspaceLayout>
                <Results />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/history"
            element={
              <AppWorkspaceLayout>
                <MyFood />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/dashboard"
            element={
              <AppWorkspaceLayout>
                <MyFood />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/feedback"
            element={
              <AppWorkspaceLayout>
                <FeedbackHub />
              </AppWorkspaceLayout>
            }
          />
          <Route
            path="/learn"
            element={
              <Navigate to="/app/food" replace />
            }
          />
          <Route
            path="/settings"
            element={
              <AppWorkspaceLayout>
                <Settings />
              </AppWorkspaceLayout>
            }
          />

          {/* Catch-all redirect to Home */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AppProvider>
  )
}
