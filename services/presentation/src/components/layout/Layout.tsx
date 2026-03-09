import type { ReactNode } from 'react';
import { Navbar } from './Navbar';

interface LayoutProps {
  children: ReactNode;
}

export function Layout({ children }: LayoutProps) {
  return (
    <div className="min-h-screen bg-background relative overflow-hidden">
      {/* Scan line effect */}
      <div className="scan-line" />

      {/* Grid overlay */}
      <div className="fixed inset-0 pointer-events-none">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_20px_20px,rgba(0,0,0,0.1)_0%,transparent_50%)] bg-[length:40px_40px] opacity-30" />
        <div className="absolute inset-0 bg-[linear-gradient(rgba(0,0,0,0.1)_0%,rgba(0,0,0,0.1)_1px,transparent_1px)] bg-[size:40px_40px] opacity-30" />
        <div className="absolute inset-0 bg-[linear-gradient(90deg,rgba(0,0,0,0.1)_0%,rgba(0,0,0,0.1)_1px,transparent_1px)] bg-[size:40px_40px] opacity-30" />
      </div>

      <Navbar />

      <main className="relative z-10">
        <div className="container mx-auto p-6 space-y-8">
          {children}
        </div>
      </main>

      <footer className="relative z-10 border-t border-primary/20 mt-20">
        <div className="container mx-auto px-4 py-8">
          <div className="text-center text-primary/60">
            <p>&#169; 2025 Subdomain Scanner. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </div>
  );
}
