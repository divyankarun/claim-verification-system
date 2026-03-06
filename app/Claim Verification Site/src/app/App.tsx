import { Tabs, TabsContent, TabsList, TabsTrigger } from './components/ui/tabs';
import { ClaimForm } from './components/ClaimForm';
import { PolicyQueries } from './components/PolicyQueries';
import { Toaster } from './components/ui/sonner';
import { FileText, HelpCircle, Shield } from 'lucide-react';
import { ImageWithFallback } from './components/figma/ImageWithFallback';

export default function App() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-gray-50">
      <Toaster />

      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center gap-3">
            <Shield className="h-8 w-8 text-blue-600" />
            <div>
              <h1 className="text-2xl text-gray-900">ClaimGuard</h1>
              <p className="text-sm text-gray-600">Insurance Claim Verification Portal</p>
            </div>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <div className="bg-gradient-to-r from-blue-700 to-indigo-800 text-white shadow-inner">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-10 text-center">
          <h2 className="text-3xl md:text-5xl font-extrabold mb-4 tracking-tight">
            Next-Gen Claim Processing
          </h2>
          <p className="text-blue-100 text-lg md:text-xl mb-6 font-light">
            Experience the future of insurance. Describe the damage, upload photos, and let our
            <span className="font-semibold text-white"> AI Verification Engine </span>
            process your claim in seconds instead of days.
          </p>
          <div className="flex flex-wrap justify-center gap-6">
            <div className="flex items-center gap-2 bg-blue-900/30 px-4 py-2 rounded-full border border-blue-500/30">
              <div className="h-2 w-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-sm font-medium text-blue-50">AI-Powered Analysis</span>
            </div>
            <div className="flex items-center gap-2 bg-blue-900/30 px-4 py-2 rounded-full border border-blue-500/30">
              <div className="h-2 w-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-sm font-medium text-blue-50">Instant IDV Evaluation</span>
            </div>
            <div className="flex items-center gap-2 bg-blue-900/30 px-4 py-2 rounded-full border border-blue-500/30">
              <div className="h-2 w-2 bg-green-400 rounded-full animate-pulse"></div>
              <span className="text-sm font-medium text-blue-50">Fraud-Proof Verification</span>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <Tabs defaultValue="claim" className="w-full">
          <TabsList className="grid w-full max-w-md mx-auto grid-cols-2 mb-8">
            <TabsTrigger value="claim" className="flex items-center gap-2">
              <FileText className="h-4 w-4" />
              Submit Claim
            </TabsTrigger>
            <TabsTrigger value="queries" className="flex items-center gap-2">
              <HelpCircle className="h-4 w-4" />
              Policy Queries
            </TabsTrigger>
          </TabsList>

          <TabsContent value="claim">
            <ClaimForm />
          </TabsContent>

          <TabsContent value="queries">
            <PolicyQueries />
          </TabsContent>
        </Tabs>
      </main>

      {/* Footer */}
      <footer className="bg-gray-900 text-gray-300 mt-16">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div>
              <h3 className="text-white mb-4">ClaimGuard</h3>
              <p className="text-sm text-gray-400">
                Your trusted partner for insurance claim verification and policy support.
              </p>
            </div>
            <div>
              <h4 className="text-white mb-4">Quick Links</h4>
              <ul className="space-y-2 text-sm">
                <li><a href="#" className="hover:text-white transition">About Us</a></li>
                <li><a href="#" className="hover:text-white transition">Contact Support</a></li>
                <li><a href="#" className="hover:text-white transition">Privacy Policy</a></li>
                <li><a href="#" className="hover:text-white transition">Terms of Service</a></li>
              </ul>
            </div>
            <div>
              <h4 className="text-white mb-4">Contact</h4>
              <ul className="space-y-2 text-sm">
                <li>Email: support@claimguard.com</li>
                <li>Phone: 1-800-CLAIM-01</li>
                <li>Hours: 24/7 Support</li>
              </ul>
            </div>
          </div>
          <div className="border-t border-gray-800 mt-8 pt-8 text-center text-sm text-gray-500">
            © 2026 ClaimGuard. All rights reserved.
          </div>
        </div>
      </footer>
    </div>
  );
}
