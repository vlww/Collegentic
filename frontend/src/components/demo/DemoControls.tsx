import { useEffect, useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Sparkles, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { exitDemoMode, isDemoSession, startDemoSession } from "@/lib/api";

/** Loads the demo student and opens the dashboard. Used by the "Try the
 * demo" buttons and by the shareable /demo link. */
export function useStartDemo() {
  const navigate = useNavigate();
  return async () => {
    await startDemoSession();
    navigate("/dashboard", { replace: true });
  };
}

/** The /demo route: a one-click link for judges and friends. */
export function DemoRoute() {
  const [ready, setReady] = useState(false);
  useEffect(() => {
    startDemoSession().then(() => setReady(true));
  }, []);
  return ready ? <Navigate to="/dashboard" replace /> : null;
}

/** A slim bar across the top of every page: "Try the demo" for a real
 * student, or "Demo student · Exit demo" while in the demo. */
export function DemoBar() {
  const navigate = useNavigate();
  const startDemo = useStartDemo();
  const demo = isDemoSession();

  if (demo) {
    return (
      <div className="flex items-center justify-center gap-3 bg-orange-tint px-4 py-1.5 text-sm text-orange border-b border-orange/20">
        <Sparkles className="h-4 w-4 shrink-0" />
        <span>You're exploring a demo student. Nothing here is real.</span>
        <Button
          variant="ghost"
          size="sm"
          className="h-7 text-orange hover:bg-orange/10 hover:text-orange"
          onClick={() => {
            exitDemoMode();
            navigate("/", { replace: true });
          }}
        >
          <X className="h-4 w-4" /> Exit demo
        </Button>
      </div>
    );
  }
  return (
    <div className="flex items-center justify-end gap-2 px-6 pt-3 text-sm">
      <Button variant="outline" size="sm" onClick={startDemo} className="border-orange/40 text-orange hover:bg-orange-tint hover:text-orange">
        <Sparkles className="h-4 w-4" /> Try the demo
      </Button>
    </div>
  );
}
