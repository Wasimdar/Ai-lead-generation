import React from 'react';
import { motion } from 'framer-motion';
import {
    Pencil,
    Sparkles,
    Zap,
    Layers,
    Globe,
    Twitter,
    Github,
    Linkedin,
    ArrowRight,
    CheckCircle2
} from 'lucide-react';
import { Button } from '@/components/ui/button';

const Landing = () => {
    return (
        <div className="min-h-screen bg-[#050505] text-white selection:bg-purple-500/30 overflow-x-hidden">
            {/* Navigation */}
            <nav className="fixed top-0 w-full z-50 border-b border-white/5 bg-black/50 backdrop-blur-xl">
                <div className="max-w-7xl mx-auto px-6 h-20 flex items-center justify-between">
                    <div className="flex items-center gap-2">
                        <div className="w-10 h-10 bg-gradient-to-tr from-purple-600 to-pink-500 rounded-xl flex items-center justify-center shadow-lg shadow-purple-500/20">
                            <Pencil className="w-6 h-6 text-white" />
                        </div>
                        <span className="font-bold text-xl tracking-tight">Pencil.ai</span>
                    </div>

                    <div className="hidden md:flex items-center gap-10 text-sm font-medium text-zinc-400">
                        <a href="#features" className="hover:text-white transition-colors">Features</a>
                        <a href="#workflow" className="hover:text-white transition-colors">Workflow</a>
                        <a href="#pricing" className="hover:text-white transition-colors">Pricing</a>
                        <a href="#about" className="hover:text-white transition-colors">About</a>
                    </div>

                    <div className="flex items-center gap-4">
                        <Button variant="ghost" className="text-zinc-400 hover:text-white hover:bg-white/5">
                            Log in
                        </Button>
                        <Button className="bg-white text-black hover:bg-zinc-200 rounded-full px-6">
                            Get Started
                        </Button>
                    </div>
                </div>
            </nav>

            {/* Hero Section */}
            <section className="relative pt-40 pb-20 px-6">
                <div className="absolute inset-0 overflow-hidden pointer-events-none">
                    <div className="absolute top-[-10%] left-[-10%] w-[40%] h-[40%] bg-purple-600/20 blur-[120px] rounded-full opacity-50" />
                    <div className="absolute bottom-[-10%] right-[-10%] w-[40%] h-[40%] bg-pink-600/20 blur-[120px] rounded-full opacity-50" />
                </div>

                <div className="max-w-7xl mx-auto text-center relative z-10">
                    <motion.div
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6 }}
                    >
                        <span className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 text-sm font-medium text-purple-400 mb-8 backdrop-blur-md">
                            <Sparkles className="w-4 h-4" />
                            <span>Next Generation Creative AI</span>
                        </span>
                    </motion.div>

                    <motion.h1
                        className="text-6xl md:text-8xl font-bold tracking-tight mb-8 leading-[1.1]"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6, delay: 0.1 }}
                    >
                        From <span className="text-transparent bg-clip-text bg-gradient-to-r from-purple-400 via-pink-400 to-orange-400">Sketch</span> to <br />
                        Production in Seconds.
                    </motion.h1>

                    <motion.p
                        className="max-w-2xl mx-auto text-zinc-400 text-lg md:text-xl mb-12 leading-relaxed"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6, delay: 0.2 }}
                    >
                        Pencil combines the intuition of hand-sketching with the power of generative AI.
                        Build high-fidelity assets, UI components, and creative ads effortlessly.
                    </motion.p>

                    <motion.div
                        className="flex flex-col sm:flex-row items-center justify-center gap-6"
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.6, delay: 0.3 }}
                    >
                        <Button size="lg" className="bg-white text-black hover:bg-zinc-200 rounded-full px-8 h-14 text-lg font-semibold group">
                            Start Sketching
                            <ArrowRight className="ml-2 w-5 h-5 group-hover:translate-x-1 transition-transform" />
                        </Button>
                        <Button size="lg" variant="outline" className="border-white/10 bg-white/5 backdrop-blur-md hover:bg-white/10 rounded-full px-8 h-14 text-lg">
                            Watch Demo
                        </Button>
                    </motion.div>

                    {/* Hero Image / Mockup */}
                    <motion.div
                        className="mt-24 relative max-w-5xl mx-auto"
                        initial={{ opacity: 0, scale: 0.95 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ duration: 0.8, delay: 0.4 }}
                    >
                        <div className="relative rounded-2xl border border-white/10 bg-zinc-900/50 p-4 shadow-2xl overflow-hidden backdrop-blur-sm">
                            <div className="absolute inset-0 bg-gradient-to-tr from-purple-500/10 to-transparent pointer-events-none" />
                            <img
                                src="https://images.unsplash.com/photo-1611162617474-5b21e879e113?auto=format&fit=crop&q=80&w=2000"
                                alt="Pencil Interface"
                                className="rounded-xl w-full h-auto"
                            />
                        </div>

                        {/* Floating Elements */}
                        <motion.div
                            className="absolute -top-12 -left-12 p-4 rounded-xl bg-zinc-900/80 border border-white/10 backdrop-blur-xl shadow-xl hidden lg:block"
                            animate={{ y: [0, -10, 0] }}
                            transition={{ duration: 4, repeat: Infinity, ease: "easeInOut" }}
                        >
                            <div className="flex items-center gap-3">
                                <div className="w-8 h-8 rounded-full bg-green-500/20 flex items-center justify-center">
                                    <CheckCircle2 className="w-5 h-5 text-green-400" />
                                </div>
                                <div className="pr-4">
                                    <p className="text-xs text-zinc-500">Auto-Refinement</p>
                                    <p className="text-sm font-bold text-white">Enhanced Sketch</p>
                                </div>
                            </div>
                        </motion.div>
                    </motion.div>
                </div>
            </section>

            {/* Features Grid */}
            <section id="features" className="py-32 px-6">
                <div className="max-w-7xl mx-auto">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
                        <FeatureCard
                            icon={<Sparkles className="w-6 h-6" />}
                            title="AI Generation"
                            description="Simply draw a rough shape and let our AI transform it into a polished vector asset."
                        />
                        <FeatureCard
                            icon={<Zap className="w-6 h-6" />}
                            title="Real-time Sync"
                            description="Export your sketches directly to Figma, Canva, or Webflow with one single click."
                        />
                        <FeatureCard
                            icon={<Layers className="w-6 h-6" />}
                            title="Infinite Canvas"
                            description="Never run out of space. Our infinite canvas grows as your ideas expand."
                        />
                    </div>
                </div>
            </section>

            {/* CTA Section */}
            <section className="py-20 px-6">
                <div className="max-w-5xl mx-auto rounded-[32px] bg-gradient-to-br from-purple-600 to-pink-600 p-12 md:p-20 text-center relative overflow-hidden">
                    <div className="absolute top-0 left-0 w-full h-full opacity-20 pointer-events-none bg-[url('https://www.transparenttextures.com/patterns/cubes.png')]" />
                    <h2 className="text-4xl md:text-5xl font-bold mb-6 relative z-10">Ready to redefine your creative workflow?</h2>
                    <p className="text-white/80 text-lg mb-10 max-w-xl mx-auto relative z-10">Join 50,000+ creators who are building the future with Pencil.ai</p>
                    <Button size="lg" className="bg-white text-black hover:bg-zinc-200 rounded-full px-10 h-14 text-lg font-bold relative z-10">
                        Get Started for Free
                    </Button>
                </div>
            </section>

            {/* Footer */}
            <footer className="border-t border-white/5 py-12 px-6">
                <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center gap-8">
                    <div className="flex items-center gap-2">
                        <Pencil className="w-5 h-5 text-purple-500" />
                        <span className="font-bold text-lg">Pencil.ai</span>
                    </div>

                    <div className="flex gap-8 text-zinc-500 text-sm">
                        <a href="#" className="hover:text-white transition-colors">Privacy</a>
                        <a href="#" className="hover:text-white transition-colors">Terms</a>
                        <a href="#" className="hover:text-white transition-colors">Status</a>
                    </div>

                    <div className="flex gap-4">
                        <Twitter className="w-5 h-5 text-zinc-500 hover:text-white cursor-pointer transition-colors" />
                        <Github className="w-5 h-5 text-zinc-500 hover:text-white cursor-pointer transition-colors" />
                        <Linkedin className="w-5 h-5 text-zinc-500 hover:text-white cursor-pointer transition-colors" />
                    </div>
                </div>
                <div className="max-w-7xl mx-auto mt-8 pt-8 border-t border-white/5 text-center text-zinc-600 text-sm">
                    © 2024 Pencil.ai. All rights reserved.
                </div>
            </footer>
        </div>
    );
};

const FeatureCard = ({ icon, title, description }: { icon: React.ReactNode, title: string, description: string }) => (
    <div className="p-8 rounded-2xl bg-white/5 border border-white/10 hover:border-white/20 transition-all group">
        <div className="w-12 h-12 rounded-lg bg-white/5 flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
            <div className="text-purple-400">{icon}</div>
        </div>
        <h3 className="text-xl font-bold mb-3">{title}</h3>
        <p className="text-zinc-500 leading-relaxed">{description}</p>
    </div>
);

export default Landing;
