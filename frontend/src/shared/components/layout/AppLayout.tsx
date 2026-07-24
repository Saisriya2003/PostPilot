import { Page } from "@/shared/types";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

interface AppLayoutProps {
  children: React.ReactNode;
  current: Page;
  navigate: (p: Page) => void;
  title: string;
  actions?: React.ReactNode;
}

export function AppLayout({ children, current, navigate, title, actions }: AppLayoutProps) {
  return (
    <div className="flex h-screen bg-[#F8F8F6] overflow-hidden" style={{ fontFamily: "Inter, sans-serif" }}>
      <Sidebar current={current} navigate={navigate} />
      <div className="flex-1 flex flex-col min-w-0 overflow-hidden">
        <TopBar title={title} navigate={navigate} actions={actions} />
        <main className="flex-1 overflow-y-auto p-6 flex flex-col">{children}</main>
      </div>
    </div>
  );
}
