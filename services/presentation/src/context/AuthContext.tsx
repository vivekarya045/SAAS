import { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { API_CONFIG } from '../config/api';

interface User {
  email: string;
  organization: string;
  name?: string;
  avatar?: string;
}

interface AuthContextType {
  user: User | null;
  setUser: (user: User | null) => void;
  login: (email: string, password: string) => Promise<void>;
  register: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  isAuthenticated: boolean;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  // ✅ Fetch current user once when component mounts
  useEffect(() => {
    const fetchUser = async () => {
      try {
        const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.me}`, {
          credentials: 'include',
        });
        if (response.ok) {
          const data = await response.json();
          setUser({ 
            email: data.email, 
            organization: data.organization,
            name: data.name || data.email.split('@')[0],
            avatar: data.avatar
          });
        }
      } catch (error) {
        console.error('Failed to fetch user', error);
      } finally {
        setLoading(false);
      }
    };
    fetchUser();
  }, []);

  const login = async (email: string, password: string) => {
    const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.login}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
      throw new Error('Login failed');
    }

    // fetch user info again
    const userInfo = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.me}`, {
      credentials: 'include',
    });
    if (userInfo.ok) {
      const data = await userInfo.json();
      setUser({ 
        email: data.email, 
        organization: data.organization,
        name: data.name || data.email.split('@')[0],
        avatar: data.avatar
      });
    }
  };
  
  const register = async (email: string, password: string) => {
    const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.register}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify({ email, password }),
    });

    if (!response.ok) {
      throw new Error('Registration failed');
    }

    const userInfo = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.me}`, {
      credentials: 'include',
    });
    if (userInfo.ok) {
      const data = await userInfo.json();
      setUser({ 
        email: data.email, 
        organization: data.organization,
        name: data.name || data.email.split('@')[0],
        avatar: data.avatar
      });
    }
  };

  const logout = async () => {
    await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.logout}`, {
      method: 'POST',
      credentials: 'include',
    });
    setUser(null);
  };

  const refreshUser = async () => {
    try {
      const response = await fetch(`${API_CONFIG.baseURL}${API_CONFIG.endpoints.me}`, {
        credentials: 'include',
      });
      if (response.ok) {
        const data = await response.json();
        setUser({ 
          email: data.email, 
          organization: data.organization,
          name: data.name || data.email.split('@')[0],
          avatar: data.avatar
        });
      }
    } catch (error) {
      console.error('Failed to refresh user', error);
    }
  };
  
  return (
    <AuthContext.Provider
      value={{
        user,
        login,
        register,
        setUser,
        logout,
        refreshUser,
        isAuthenticated: !!user,
        loading,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
}
