import { useState } from "react";
import { Page } from "@/shared/types";
import { 
  Sparkles, 
  Mail, 
  Lock, 
  Eye, 
  EyeOff, 
  ArrowRight, 
  Star, 
  Users, 
  Send, 
  ShieldCheck, 
  Sun, 
  HelpCircle, 
  AlertCircle,
  TrendingUp
} from "lucide-react";
import { apiClient, setTokens } from "@/shared/utils/apiClient";
import { resolveHomeRoute } from "../utils/authNavigation";

export function LoginPage({ navigate }: { navigate: (p: Page) => void }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);

    try {
      const data = await apiClient("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password })
      });

      setTokens(data.access_token, data.refresh_token);

      // Fetch user profile from /auth/me (backend single source of truth)
      const userProfile = await apiClient("/api/v1/auth/me");
      const targetRoute = resolveHomeRoute(userProfile);
      navigate(targetRoute);
    } catch (err: any) {
      setError(err.message || "Failed to sign in. Please check credentials.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen lg:h-screen w-full bg-[#EBF3ED] flex items-center justify-center p-3 sm:p-4 lg:p-5 font-sans selection:bg-[#16A34A]/20 selection:text-[#15803D] overflow-y-auto lg:overflow-hidden">
      {/* Outer Shell - Spans 100% full width to screen edges */}
      <div className="w-full h-full lg:h-[calc(100vh-2.5rem)] grid grid-cols-1 lg:grid-cols-12 gap-5 lg:gap-6 items-stretch">
        
        {/* ========================================================================= */}
        {/* LEFT MARKETING PANEL */}
        {/* ========================================================================= */}
        <div className="lg:col-span-6 xl:col-span-6 bg-gradient-to-br from-[#F4F9F5] via-[#EBF4EE] to-[#E3EFE6] rounded-[32px] p-6 lg:p-8 xl:p-10 flex flex-col justify-between relative overflow-hidden border border-[#D3E5D8]/70 shadow-sm h-full">
          
          {/* Subtle Dot Grid Background Pattern */}
          <div className="absolute top-0 right-0 w-64 h-64 opacity-20 pointer-events-none">
            <svg width="100%" height="100%" fill="none" xmlns="http://www.w3.org/2000/svg">
              <pattern id="dotGrid" x="0" y="0" width="20" height="20" patternUnits="userSpaceOnUse">
                <circle cx="2" cy="2" r="2" fill="#15803D" />
              </pattern>
              <rect width="100%" height="100%" fill="url(#dotGrid)" />
            </svg>
          </div>

          {/* Top Header: Logo + AI Pill Badge */}
          <div className="relative z-10">
            <div className="flex items-center justify-between gap-4 mb-4 lg:mb-6">
              {/* Brand Logo */}
              <div className="flex items-center gap-3">
                <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-[#15803D] via-[#16A34A] to-[#22C55E] flex items-center justify-center shadow-md shadow-[#16A34A]/20">
                  <Send className="w-5 h-5 text-white transform -rotate-12 translate-x-[1px]" />
                </div>
                <span className="text-2xl font-extrabold tracking-tight text-[#0F172A]">
                  Post<span className="text-[#16A34A]">Pilot</span>
                </span>
              </div>
            </div>

            {/* AI Pill Badge */}
            <div className="inline-flex items-center gap-2 bg-white/90 backdrop-blur-sm border border-[#C2E0CC] px-3.5 py-1.5 rounded-full shadow-2xs mb-4">
              <Sparkles className="w-4 h-4 text-[#16A34A]" />
              <span className="text-xs font-bold text-[#15803D] tracking-wide">
                AI-Powered Social Media Automation
              </span>
            </div>

            {/* Main Headline */}
            <h1 className="text-3xl lg:text-4xl xl:text-5xl font-extrabold text-[#0F172A] leading-[1.12] tracking-tight">
              Automate.<br />
              Optimize.<br />
              <span className="text-[#16A34A]">Outperform.</span>
            </h1>

            {/* Green Accent Line */}
            <div className="w-12 h-1.5 bg-[#16A34A] rounded-full mt-3 mb-4" />

            {/* Description */}
            <p className="text-[#475569] text-xs lg:text-sm xl:text-base leading-relaxed max-w-lg font-medium">
              PostPilot cuts your social media workflow from 8 hours a week to under 90 minutes. AI caption generation is exceptional.
            </p>
          </div>

          {/* SaaS Visual Illustration Composition */}
          <div className="relative z-10 my-3 py-2 flex items-center justify-center">
            <div className="relative w-full max-w-[420px] h-[180px] lg:h-[200px] flex items-center justify-center">
              
              {/* Dotted Curved Flight Path */}
              <svg className="absolute inset-0 w-full h-full pointer-events-none" viewBox="0 0 420 200" fill="none">
                <path d="M 210 160 C 260 100, 300 140, 350 60" stroke="#16A34A" strokeWidth="2" strokeDasharray="4 4" opacity="0.4" />
              </svg>

              {/* Central Floating Social Post Card */}
              <div className="absolute left-8 top-2 w-[195px] bg-white/95 backdrop-blur-md rounded-2xl p-3 shadow-xl shadow-slate-300/40 border border-slate-100 transform -rotate-2 hover:rotate-0 transition-transform duration-300">
                <div className="flex items-center gap-2 mb-2">
                  <div className="w-4.5 h-4.5 rounded-full bg-[#16A34A] flex items-center justify-center text-[10px] text-white font-bold">P</div>
                  <div className="h-2 w-14 bg-slate-200 rounded-full" />
                </div>
                <div className="w-full h-16 bg-gradient-to-tr from-[#DCFCE7] to-[#F0FDF4] rounded-xl mb-2 flex items-center justify-center border border-[#BBF7D0]">
                  <div className="w-7 h-7 rounded-lg bg-[#16A34A]/20 flex items-center justify-center">
                    <Send className="w-3.5 h-3.5 text-[#16A34A]" />
                  </div>
                </div>
                <div className="h-1.5 w-full bg-slate-100 rounded-full mb-1" />
                <div className="h-1.5 w-3/4 bg-slate-100 rounded-full" />
              </div>

              {/* Floating AI Generation Badge */}
              <div className="absolute left-4 bottom-2 bg-gradient-to-r from-[#16A34A] to-[#15803D] text-white px-3 py-1.5 rounded-xl shadow-lg shadow-[#16A34A]/30 flex items-center gap-1.5 transform rotate-3 hover:scale-105 transition-transform duration-200">
                <Sparkles className="w-3.5 h-3.5" />
                <span className="text-xs font-extrabold tracking-wider">Ai</span>
              </div>

              {/* Floating Analytics Growth Card */}
              <div className="absolute right-6 bottom-1 w-[150px] bg-white/95 backdrop-blur-md rounded-2xl p-2.5 shadow-xl shadow-slate-300/40 border border-slate-100 transform rotate-2 hover:rotate-0 transition-transform duration-300">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider">Growth</span>
                  <div className="w-4 h-4 rounded-full bg-[#DCFCE7] flex items-center justify-center">
                    <TrendingUp className="w-2.5 h-2.5 text-[#16A34A]" />
                  </div>
                </div>
                <div className="flex items-end gap-1 h-9 pt-0.5">
                  <div className="flex-1 bg-[#DCFCE7] h-[40%] rounded-t" />
                  <div className="flex-1 bg-[#DCFCE7] h-[65%] rounded-t" />
                  <div className="flex-1 bg-[#86EFAC] h-[85%] rounded-t" />
                  <div className="flex-1 bg-[#16A34A] h-[100%] rounded-t" />
                </div>
              </div>

              {/* Floating Social Media Platform Symbols */}
              <div className="absolute top-0 left-[140px] w-8 h-8 rounded-full bg-gradient-to-tr from-[#F9CE34] via-[#EE2A7B] to-[#6228D7] text-white flex items-center justify-center shadow-md transform -translate-y-1 hover:scale-110 transition-transform">
                <svg className="w-3.5 h-3.5 fill-current" viewBox="0 0 24 24"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zm0-2.163c-3.259 0-3.667.014-4.947.072-4.358.2-6.78 2.618-6.98 6.98-.059 1.281-.073 1.689-.073 4.948 0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98 1.281.058 1.689.072 4.948.072 3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98-1.281-.059-1.69-.073-4.949-.073zm0 5.838c-3.403 0-6.162 2.759-6.162 6.162s2.759 6.163 6.162 6.163 6.162-2.759 6.162-6.163c0-3.403-2.759-6.162-6.162-6.162zm0 10.162c-2.209 0-4-1.79-4-4 0-2.209 1.791-4 4-4s4 1.791 4 4c0 2.21-1.791 4-4 4zm6.406-11.845c-.796 0-1.441.645-1.441 1.44s.645 1.44 1.441 1.44c.795 0 1.439-.645 1.439-1.44s-.644-1.44-1.439-1.44z"/></svg>
              </div>

              <div className="absolute top-3 right-[115px] w-8 h-8 rounded-full bg-[#0077B5] text-white flex items-center justify-center shadow-md">
                <span className="font-extrabold text-xs tracking-tight">in</span>
              </div>

              <div className="absolute top-10 left-[100px] w-7.5 h-7.5 rounded-full bg-[#0F172A] text-white flex items-center justify-center shadow-md">
                <span className="font-extrabold text-[11px]">𝕏</span>
              </div>

              <div className="absolute top-24 left-[90px] w-8 h-8 rounded-full bg-[#1877F2] text-white flex items-center justify-center shadow-md">
                <span className="font-extrabold text-sm leading-none">f</span>
              </div>

              <div className="absolute top-20 right-[70px] w-7 h-7 rounded-full bg-black text-white flex items-center justify-center shadow-md">
                <span className="text-[11px]">🎵</span>
              </div>

              <div className="absolute bottom-4 right-[110px] w-7 h-7 rounded-full bg-[#FF0000] text-white flex items-center justify-center shadow-md">
                <div className="w-0 h-0 border-y-[3.5px] border-y-transparent border-l-[6px] border-l-white ml-0.5" />
              </div>

              <div className="absolute top-1 right-3 transform rotate-12">
                <div className="w-9 h-9 rounded-full bg-gradient-to-tr from-[#16A34A] to-[#4ADE80] text-white flex items-center justify-center shadow-md shadow-[#16A34A]/30">
                  <Send className="w-4.5 h-4.5 text-white transform -rotate-12 translate-x-[1px]" />
                </div>
              </div>

            </div>
          </div>

          {/* Testimonial Section */}
          <div className="relative z-10 mb-3 lg:mb-4">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-full bg-gradient-to-tr from-[#15803D] to-[#16A34A] flex items-center justify-center text-white font-extrabold text-xs shadow-xs">
                JK
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <p className="text-[#0F172A] text-xs lg:text-sm font-bold">James Kim</p>
                  <div className="flex gap-0.5 text-amber-400">
                    {[...Array(5)].map((_, i) => (
                      <Star key={i} className="w-3 h-3 fill-amber-400 text-amber-400" />
                    ))}
                  </div>
                </div>
                <p className="text-[#64748B] text-xs font-medium">Head of Marketing, TechCorp Global</p>
              </div>
            </div>
          </div>

          {/* Statistics Card */}
          <div className="relative z-10 bg-white/90 backdrop-blur-md border border-[#D3E5D8] rounded-2xl p-3.5 lg:p-4 shadow-xs grid grid-cols-3 divide-x divide-slate-100 mb-3 lg:mb-4">
            
            <div className="flex flex-col items-center text-center px-1">
              <div className="w-6 h-6 rounded-md bg-[#DCFCE7] flex items-center justify-center mb-1">
                <Users className="w-3.5 h-3.5 text-[#16A34A]" />
              </div>
              <p className="text-[#0F172A] text-base lg:text-lg xl:text-xl font-extrabold">150K+</p>
              <p className="text-[#64748B] text-[11px] font-medium mt-0.5">Active Users</p>
            </div>

            <div className="flex flex-col items-center text-center px-1">
              <div className="w-6 h-6 rounded-md bg-[#DCFCE7] flex items-center justify-center mb-1">
                <Send className="w-3 h-3 text-[#16A34A] transform -rotate-12" />
              </div>
              <p className="text-[#0F172A] text-base lg:text-lg xl:text-xl font-extrabold">4.2M</p>
              <p className="text-[#64748B] text-[11px] font-medium mt-0.5">Posts Published</p>
            </div>

            <div className="flex flex-col items-center text-center px-1">
              <div className="w-6 h-6 rounded-md bg-[#DCFCE7] flex items-center justify-center mb-1">
                <ShieldCheck className="w-3.5 h-3.5 text-[#16A34A]" />
              </div>
              <p className="text-[#0F172A] text-base lg:text-lg xl:text-xl font-extrabold">99.9%</p>
              <p className="text-[#64748B] text-[11px] font-medium mt-0.5">Uptime SLA</p>
            </div>

          </div>

          {/* Trusted Brands Footer */}
          <div className="relative z-10 pt-2.5 border-t border-[#D3E5D8]/50">
            <p className="text-[11px] font-bold text-[#64748B] text-center uppercase tracking-wider mb-2">
              Trusted by 10,000+ teams worldwide
            </p>
            <div className="flex items-center justify-between opacity-70 grayscale hover:grayscale-0 transition-all duration-300 px-2 text-slate-600 font-bold text-xs lg:text-sm">
              <span className="font-semibold tracking-tight hover:text-[#FF7A59]">HubSpot</span>
              <span className="font-semibold tracking-tight hover:text-[#96BF48]">shopify</span>
              <span className="font-bold tracking-tight hover:text-black">N Notion</span>
              <span className="font-semibold tracking-tight hover:text-[#00C4CC]">Canva</span>
              <span className="font-bold tracking-tight hover:text-[#4A154B]"># slack</span>
            </div>
          </div>

        </div>

        {/* ========================================================================= */}
        {/* RIGHT LOGIN PANEL */}
        {/* ========================================================================= */}
        <div className="lg:col-span-6 xl:col-span-6 bg-white/95 backdrop-blur-md rounded-[32px] p-6 lg:p-8 xl:p-10 flex flex-col justify-between relative shadow-xl shadow-slate-200/50 border border-slate-100 h-full">
          
          {/* Top Tool Header */}
          <div className="flex items-center justify-end gap-3 text-xs font-medium text-[#64748B]">
            <button type="button" className="p-1 rounded-lg hover:bg-slate-100 text-slate-500 transition-colors" title="Toggle Theme">
              <Sun className="w-4 h-4" />
            </button>
            <button type="button" className="hover:text-slate-900 transition-colors">
              Need help?
            </button>
            <span className="text-slate-200">|</span>
            <button type="button" className="inline-flex items-center gap-1.5 hover:text-slate-900 transition-colors">
              <HelpCircle className="w-3.5 h-3.5 text-[#16A34A]" />
              <span>Ask Gemini</span>
            </button>
          </div>

          {/* Login Hero Section */}
          <div className="my-auto py-2 w-full max-w-[440px] mx-auto">
            
            {/* Circular Green PostPilot Emblem */}
            <div className="flex justify-center mb-4">
              <div className="relative">
                <div className="w-14 h-14 rounded-full bg-gradient-to-b from-[#DCFCE7] to-[#F0FDF4] border border-[#BBF7D0] shadow-inner flex items-center justify-center p-2">
                  <div className="w-10 h-10 rounded-full bg-gradient-to-tr from-[#16A34A] to-[#22C55E] flex items-center justify-center shadow-md shadow-[#16A34A]/30">
                    <Send className="w-4.5 h-4.5 text-white transform -rotate-12 translate-x-[1px]" />
                  </div>
                </div>
                {/* Decorative sparkles */}
                <Sparkles className="w-4 h-4 text-[#16A34A] absolute -top-1 -right-1 animate-pulse" />
                <Sparkles className="w-3.5 h-3.5 text-[#22C55E] absolute -bottom-1 -left-1 opacity-70" />
              </div>
            </div>

            <h2 className="text-2xl lg:text-3xl xl:text-4xl font-extrabold text-[#0F172A] tracking-tight text-center">
              Welcome back
            </h2>
            <p className="text-xs lg:text-sm font-medium text-[#64748B] text-center mt-1.5 mb-6">
              Sign in to continue to PostPilot
            </p>

            {/* Error Alert Box */}
            {error && (
              <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-xl flex items-center gap-2.5 text-xs lg:text-sm text-red-700 shadow-2xs">
                <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-500" />
                <span className="font-medium">{error}</span>
              </div>
            )}

            {/* Login Form */}
            <form className="flex flex-col gap-3.5" onSubmit={handleSubmit}>
              
              {/* Email Input */}
              <div>
                <label className="text-xs font-semibold text-[#334155] mb-1.5 block">
                  Email
                </label>
                <div className="relative">
                  <Mail className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#94A3B8] w-4 h-4 pointer-events-none" />
                  <input
                    type="email"
                    required
                    placeholder="you@gmail.com"
                    value={email}
                    onChange={e => setEmail(e.target.value)}
                    className="w-full bg-white border border-[#E2E8F0] rounded-xl pl-10 pr-4 py-3 text-xs lg:text-sm text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#16A34A]/20 focus:border-[#16A34A] transition-all duration-200 font-medium shadow-2xs"
                  />
                </div>
              </div>

              {/* Password Input */}
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-xs font-semibold text-[#334155]">
                    Password
                  </label>
                  <button 
                    type="button" 
                    onClick={() => navigate("forgot-password")} 
                    className="text-xs font-semibold text-[#16A34A] hover:text-[#15803D] hover:underline transition-colors"
                  >
                    Forgot password?
                  </button>
                </div>
                <div className="relative">
                  <Lock className="absolute left-3.5 top-1/2 -translate-y-1/2 text-[#94A3B8] w-4 h-4 pointer-events-none" />
                  <input
                    type={showPassword ? "text" : "password"}
                    required
                    placeholder="Enter your password"
                    value={password}
                    onChange={e => setPassword(e.target.value)}
                    className="w-full bg-white border border-[#E2E8F0] rounded-xl pl-10 pr-10 py-3 text-xs lg:text-sm text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#16A34A]/20 focus:border-[#16A34A] transition-all duration-200 font-medium shadow-2xs"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword(!showPassword)}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-[#94A3B8] hover:text-[#475569] transition-colors"
                  >
                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                  </button>
                </div>
              </div>

              {/* Full Width Sign In Button */}
              <button
                type="submit"
                disabled={loading}
                className="w-full bg-gradient-to-r from-[#16A34A] to-[#15803D] hover:from-[#15803D] hover:to-[#166534] text-white font-semibold py-3.5 px-6 rounded-xl shadow-md shadow-[#16A34A]/20 hover:shadow-lg hover:shadow-[#16A34A]/25 active:scale-[0.99] transition-all duration-200 flex items-center justify-center gap-2 text-xs lg:text-sm disabled:opacity-70 disabled:pointer-events-none mt-1"
              >
                {loading ? (
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin" />
                    <span>Signing in...</span>
                  </div>
                ) : (
                  <>
                    <span>Sign in</span>
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </form>

            {/* Social Login Divider */}
            <div className="flex items-center gap-3 my-5">
              <div className="flex-1 h-px bg-slate-200" />
              <span className="text-[11px] font-semibold text-[#94A3B8] uppercase tracking-wider">or</span>
              <div className="flex-1 h-px bg-slate-200" />
            </div>

            {/* Social Login Buttons */}
            <div className="grid grid-cols-3 gap-2.5">
              {/* Google Button */}
              <button
                type="button"
                onClick={() => navigate("2fa")}
                className="flex items-center justify-center gap-2 bg-white border border-[#E2E8F0] hover:bg-slate-50 hover:border-slate-300 py-2.5 px-3 rounded-xl text-xs font-semibold text-[#334155] shadow-2xs transition-all duration-200"
              >
                <svg className="w-4 h-4 flex-shrink-0" viewBox="0 0 24 24">
                  <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
                  <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
                  <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/>
                  <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/>
                </svg>
                <span>Google</span>
              </button>

              {/* Meta Button */}
              <button
                type="button"
                onClick={() => navigate("2fa")}
                className="flex items-center justify-center gap-2 bg-white border border-[#E2E8F0] hover:bg-slate-50 hover:border-slate-300 py-2.5 px-3 rounded-xl text-xs font-semibold text-[#334155] shadow-2xs transition-all duration-200"
              >
                <svg className="w-4 h-4 flex-shrink-0 fill-[#1877F2]" viewBox="0 0 24 24">
                  <path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/>
                </svg>
                <span>Meta</span>
              </button>

              {/* Microsoft Button */}
              <button
                type="button"
                onClick={() => navigate("2fa")}
                className="flex items-center justify-center gap-2 bg-white border border-[#E2E8F0] hover:bg-slate-50 hover:border-slate-300 py-2.5 px-3 rounded-xl text-xs font-semibold text-[#334155] shadow-2xs transition-all duration-200"
              >
                <svg className="w-4 h-4 flex-shrink-0" viewBox="0 0 23 23">
                  <path fill="#F35325" d="M1 1h10v10H1z"/>
                  <path fill="#81BC06" d="M12 1h10v10H1z"/>
                  <path fill="#05A6F0" d="M1 12h10v10H1z"/>
                  <path fill="#FFBA08" d="M12 12h10v10H12z"/>
                </svg>
                <span>Microsoft</span>
              </button>
            </div>

          </div>

          {/* Bottom Registration Link */}
          <p className="text-center text-xs lg:text-sm text-[#64748B] mt-4 font-medium">
            Don&apos;t have an account?{" "}
            <button 
              type="button" 
              onClick={() => navigate("signup")} 
              className="text-[#16A34A] font-semibold hover:text-[#15803D] hover:underline ml-1 transition-colors"
            >
              Create account
            </button>
          </p>

        </div>

      </div>
    </div>
  );
}

