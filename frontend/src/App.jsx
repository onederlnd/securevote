import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import Login from './pages/Login'
import Ballot from './pages/Ballot'
import Receipt from './pages/Receipt'
import Dashboard from './pages/admin/Dashboard'
import AuditLog from './pages/admin/AuditLog'
import Registry from './pages/admin/Registry'

const token = () => localStorage.getItem('token')
const isAdmin = () => localStorage.getItem('role') === 'admin'

function PrivateRoute({ children }) {
  return token() ? children : <Navigate to="/login" replace />
}

function AdminRoute({ children }) {
  return token() && isAdmin() ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />

        <Route path="/" element={<PrivateRoute><Ballot /></PrivateRoute>} />
        <Route path="/ballot" element={<PrivateRoute><Ballot /></PrivateRoute>} />
        <Route path="/receipt/:id" element={<PrivateRoute><Receipt /></PrivateRoute>} />

        <Route path="/admin" element={<AdminRoute><Dashboard /></AdminRoute>} />
        <Route path="/admin/audit" element={<AdminRoute><AuditLog /></AdminRoute>} />
        <Route path="/admin/registry" element={<AdminRoute><Registry /></AdminRoute>} />

        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}