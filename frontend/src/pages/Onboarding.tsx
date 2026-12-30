import { useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles } from "lucide-react";
import { AddCollegeForm } from "@/components/collegentic/AddCollegeForm";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { getColleges } from "@/lib/api";
import { useStartDemo } from "@/components/demo/DemoControls";
import logo from "@/assets/logo.png";

// 12-direction stacked drop-shadow, each with its own small blur — the
// standard way to fake a solid outline around a transparent PNG's actual
// silhouette in CSS (a single drop-shadow only offsets one copy; `filter`
// accepts a space-separated list of drop-shadows natively, unlike
// Tailwind's own drop-shadow-[...] utility, which overwrites rather than
// stacks when repeated). More directions (was 8) plus a touch of blur (was
// a hard 0) rounds the corners the 8-direction version left visibly
// faceted and softens the edge instead of a crisp cutout ring.
const LOGO_OUTLINE_FILTER = Array.from({ length: 12 }, (_, i) => {
  const angle = (i / 12) * 2 * Math.PI;
  const x = (1.6 * Math.cos(angle)).toFixed(2);
  const y = (1.6 * Math.sin(angle)).toFixed(2);
  return `drop-shadow(${x}px ${y}px 0.5px #fff)`;
}).join(" ");

/**
 * First screen for a student with no colleges yet. Two ways in: the demo
 * (instant, a pre-built fictional student, no typing) or adding their own
 * colleges, which starts real research and jumps straight to the Colleges
 * page so they can watch it happen.
 */
export function Onboarding() {
  const navigate = useNavigate();

  useEffect(() => {
    getColleges().then((colleges) => {
      if (colleges.length > 0) navigate("/dashboard", { replace: true });
    });
  }, [navigate]);

  function goToCollegesNow() {
    navigate("/colleges", { replace: true, state: { justSubmitted: true } });
  }

  const handleTryDemo = useStartDemo();

  return (
    <div className="min-h-screen bg-navy text-navy-foreground flex items-center justify-center px-4 py-12">
      <div className="max-w-lg w-full space-y-6">
        <div className="flex flex-col items-center gap-2">
          <img
            src={logo}
            alt=""
            className="h-20 w-20 object-contain"
            style={{ filter: LOGO_OUTLINE_FILTER }}
          />
          <span
            className="uppercase text-6xl leading-none text-white"
            style={{ fontFamily: "'Maintanker', sans-serif" }}
          >
            Collegentic
          </span>
        </div>

        <div className="text-center space-y-2">
          <h1 className="text-2xl font-semibold">Let's get your applications organized.</h1>
        </div>

        <Card className="bg-card text-card-foreground border-orange/40">
          <CardContent className="space-y-3 text-center">
            <p className="text-sm text-muted-foreground">
              See it in action first: a demo student with 6 colleges, essays in
              progress and a real conflict, loaded instantly.
            </p>
            <Button
              size="lg"
              className="w-full bg-orange text-orange-foreground hover:bg-orange/90"
              onClick={handleTryDemo}
            >
              <Sparkles className="h-4 w-4" /> Try the demo
            </Button>
          </CardContent>
        </Card>

        <div className="flex items-center gap-3 text-navy-foreground/50">
          <div className="h-px flex-1 bg-navy-foreground/20" />
          <span className="text-xs uppercase tracking-wide">or start your own</span>
          <div className="h-px flex-1 bg-navy-foreground/20" />
        </div>

        <div className="bg-card text-card-foreground rounded-xl border shadow-sm">
          <AddCollegeForm onDone={() => {}} onSubmitStart={goToCollegesNow} />
        </div>

        <p className="text-center text-xs text-navy-foreground/60">
          No account needed. Your list stays in this browser.
        </p>
      </div>
    </div>
  );
}
