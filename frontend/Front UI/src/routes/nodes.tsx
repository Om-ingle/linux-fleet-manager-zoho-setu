import { createFileRoute } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { ChevronDown, Loader2, Play, Plus, RotateCcw, Terminal, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/lib/api/client";
import { PageHeader } from "@/components/fleet/page-header";
import { NodeStatusBadge } from "@/components/fleet/status-badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Checkbox } from "@/components/ui/checkbox";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { formatRelative } from "@/lib/format";

export const Route = createFileRoute("/nodes")({
  head: () => ({
    meta: [
      { title: "Nodes — Linux Fleet Manager" },
      { name: "description", content: "Manage your Linux fleet — add, remove, and act on nodes." },
      { property: "og:title", content: "Nodes — Linux Fleet Manager" },
    ],
  }),
  component: NodesPage,
});

function NodesPage() {
  const nodes = api.useNodes();
  const playbooks = api.usePlaybooks();
  const [selected, setSelected] = useState<Set<string>>(new Set());
  const [addOpen, setAddOpen] = useState(false);

  const allSelected = nodes.length > 0 && selected.size === nodes.length;
  const toggleAll = () => {
    setSelected(allSelected ? new Set() : new Set(nodes.map((n) => n.id)));
  };
  const toggleOne = (id: string) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  };

  const runOnSelected = (pbId: string) => {
    if (selected.size === 0) {
      toast.error("Select at least one node");
      return;
    }
    api.runPlaybook(pbId, Array.from(selected));
    const pb = playbooks.find((p) => p.id === pbId);
    toast.success(`Ran ${pb?.name} on ${selected.size} node${selected.size > 1 ? "s" : ""}`);
  };

  return (
    <div>
      <PageHeader
        title="Nodes"
        description="Your fleet in one table. Manage, restart, or run playbooks inline."
        actions={
          <>
            <DropdownMenu>
              <DropdownMenuTrigger asChild>
                <Button variant="outline" size="sm" disabled={selected.size === 0}>
                  <Play className="mr-2 h-4 w-4" />
                  Run playbook
                  <ChevronDown className="ml-2 h-3.5 w-3.5" />
                </Button>
              </DropdownMenuTrigger>
              <DropdownMenuContent align="end" className="w-56">
                <DropdownMenuLabel>On {selected.size} selected</DropdownMenuLabel>
                <DropdownMenuSeparator />
                {playbooks.map((pb) => (
                  <DropdownMenuItem key={pb.id} onSelect={() => runOnSelected(pb.id)}>
                    {pb.name}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>
            <AddNodeDialog open={addOpen} onOpenChange={setAddOpen} />
          </>
        }
      />
      <div className="p-6">
        <Card className="overflow-hidden p-0">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead className="w-10">
                  <Checkbox checked={allSelected} onCheckedChange={toggleAll} aria-label="Select all" />
                </TableHead>
                <TableHead>Hostname</TableHead>
                <TableHead>IP</TableHead>
                <TableHead>Status</TableHead>
                <TableHead>CPU</TableHead>
                <TableHead>Memory</TableHead>
                <TableHead>Disk</TableHead>
                <TableHead>Last seen</TableHead>
                <TableHead className="text-right">Actions</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {nodes.map((n) => (
                <TableRow key={n.id} data-state={selected.has(n.id) ? "selected" : undefined}>
                  <TableCell>
                    <Checkbox checked={selected.has(n.id)} onCheckedChange={() => toggleOne(n.id)} />
                  </TableCell>
                  <TableCell>
                    <div className="font-medium">{n.hostname}</div>
                    <div className="text-xs text-muted-foreground">
                      {n.role} · {n.region}
                    </div>
                  </TableCell>
                  <TableCell className="font-mono text-xs">{n.ip}</TableCell>
                  <TableCell><NodeStatusBadge status={n.status} /></TableCell>
                  <TableCell className="w-28"><Stat value={n.cpu} status={n.status} /></TableCell>
                  <TableCell className="w-28"><Stat value={n.memory} status={n.status} /></TableCell>
                  <TableCell className="w-28"><Stat value={n.disk} status={n.status} /></TableCell>
                  <TableCell className="text-xs text-muted-foreground">{formatRelative(n.lastSeen)}</TableCell>
                  <TableCell className="text-right">
                    <div className="flex items-center justify-end gap-1">
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => {
                          api.restartNode(n.id);
                          toast.success(`${n.hostname} restarted`);
                        }}
                        title="Restart"
                      >
                        <RotateCcw className="h-3.5 w-3.5" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => toast.info(`ssh ${n.sshUser ?? "root"}@${n.ip}`)}
                        title="SSH"
                      >
                        <Terminal className="h-3.5 w-3.5" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => {
                          api.deleteNode(n.id);
                          toast.success(`${n.hostname} removed`);
                        }}
                        title="Delete"
                      >
                        <Trash2 className="h-3.5 w-3.5 text-destructive" />
                      </Button>
                    </div>
                  </TableCell>
                </TableRow>
              ))}
              {nodes.length === 0 && (
                <TableRow>
                  <TableCell colSpan={9} className="py-10 text-center text-sm text-muted-foreground">
                    No nodes yet. Add your first node to get started.
                  </TableCell>
                </TableRow>
              )}
            </TableBody>
          </Table>
        </Card>
      </div>
    </div>
  );
}

function Stat({ value, status }: { value: number; status: string }) {
  if (status === "down") return <span className="text-xs text-muted-foreground">—</span>;
  const tone =
    value > 85 ? "[&>div]:bg-destructive" : value > 70 ? "[&>div]:bg-warning" : "[&>div]:bg-success";
  return (
    <div className="space-y-1">
      <div className="text-xs tabular-nums">{value}%</div>
      <Progress value={value} className={`h-1 ${tone}`} />
    </div>
  );
}

function AddNodeDialog({ open, onOpenChange }: { open: boolean; onOpenChange: (b: boolean) => void }) {
  const [hostname, setHostname] = useState("");
  const [ip, setIp] = useState("");
  const [sshUser, setSshUser] = useState("ops");
  const [sshPort, setSshPort] = useState("22");
  const [role, setRole] = useState("web");
  const [region, setRegion] = useState("IN-WE");
  const [testing, setTesting] = useState(false);

  const reset = () => {
    setHostname(""); setIp(""); setSshUser("ops"); setSshPort("22"); setRole("web"); setRegion("IN-WE");
  };

  const submit = async () => {
    if (!hostname || !ip) {
      toast.error("Hostname and IP are required");
      return;
    }
    setTesting(true);
    try {
      await api.addNode({ hostname, ip, sshUser, sshPort: Number(sshPort) || 22, role, region });
      toast.success(`${hostname} added`);
    } catch {
      return;
    } finally {
      setTesting(false);
    }
    reset();
    onOpenChange(false);
  };

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogTrigger asChild>
        <Button size="sm">
          <Plus className="mr-2 h-4 w-4" /> Add node
        </Button>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add a node</DialogTitle>
        </DialogHeader>
        <div className="grid gap-4 py-2">
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="hostname">Hostname</Label>
              <Input id="hostname" value={hostname} onChange={(e) => setHostname(e.target.value)} placeholder="web-03" />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="ip">IP address</Label>
              <Input id="ip" value={ip} onChange={(e) => setIp(e.target.value)} placeholder="10.0.0.13" />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="sshUser">SSH user</Label>
              <Input id="sshUser" value={sshUser} onChange={(e) => setSshUser(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="sshPort">SSH port</Label>
              <Input id="sshPort" value={sshPort} onChange={(e) => setSshPort(e.target.value)} />
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="role">Role</Label>
              <Input id="role" value={role} onChange={(e) => setRole(e.target.value)} />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="region">Region</Label>
              <Input id="region" value={region} onChange={(e) => setRegion(e.target.value)} />
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="ghost" onClick={() => onOpenChange(false)}>Cancel</Button>
          <Button onClick={submit} disabled={testing}>
            {testing && <Loader2 className="mr-2 h-4 w-4 animate-spin" />}
            {testing ? "Testing connection…" : "Add node"}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
