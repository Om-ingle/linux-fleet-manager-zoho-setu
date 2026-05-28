import { Link, useRouterState } from "@tanstack/react-router";
import {
  Activity,
  BarChart3,
  Bot,
  LayoutDashboard,
  Leaf,
  LineChart,
  Server,
  Settings,
  Sparkles,
  Clock3,
  Zap,
} from "lucide-react";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar";

const main = [
  { title: "Dashboard", url: "/", icon: LayoutDashboard },
  { title: "Nodes", url: "/nodes", icon: Server },
  { title: "Predictions", url: "/predictions", icon: Sparkles },
  { title: "Carbon", url: "/carbon", icon: Leaf },
] as const;

const ops = [
  { title: "Automation", url: "/automation", icon: Bot },
  { title: "Background Jobs", url: "/jobs", icon: Clock3 },
  { title: "Metrics", url: "/metrics", icon: LineChart },
  { title: "Demand Response", url: "/demand-response", icon: Zap },
] as const;

const sys = [{ title: "Settings", url: "/settings", icon: Settings }] as const;

export function AppSidebar() {
  const pathname = useRouterState({ select: (r) => r.location.pathname });
  const isActive = (url: string) => (url === "/" ? pathname === "/" : pathname.startsWith(url));

  const renderGroup = (label: string, items: ReadonlyArray<{ title: string; url: string; icon: typeof Activity }>) => (
    <SidebarGroup>
      <SidebarGroupLabel>{label}</SidebarGroupLabel>
      <SidebarGroupContent>
        <SidebarMenu>
          {items.map((item) => (
            <SidebarMenuItem key={item.url}>
              <SidebarMenuButton asChild isActive={isActive(item.url)} tooltip={item.title}>
                <Link to={item.url} className="flex items-center gap-2">
                  <item.icon className="h-4 w-4" />
                  <span>{item.title}</span>
                </Link>
              </SidebarMenuButton>
            </SidebarMenuItem>
          ))}
        </SidebarMenu>
      </SidebarGroupContent>
    </SidebarGroup>
  );

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <div className="flex items-center gap-2 px-2 py-1.5">
          <div className="flex h-7 w-7 items-center justify-center rounded-md bg-primary text-primary-foreground">
            <BarChart3 className="h-4 w-4" />
          </div>
          <div className="flex flex-col group-data-[collapsible=icon]:hidden">
            <span className="text-sm font-semibold leading-tight">Linux Fleet</span>
            <span className="text-[10px] text-muted-foreground leading-tight">Manager</span>
          </div>
        </div>
      </SidebarHeader>
      <SidebarContent>
        {renderGroup("Overview", main)}
        {renderGroup("Operations", ops)}
        {renderGroup("System", sys)}
      </SidebarContent>
    </Sidebar>
  );
}
