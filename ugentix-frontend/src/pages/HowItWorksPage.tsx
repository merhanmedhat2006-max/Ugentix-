import { PageHero } from '../components/sections/PageHero';
import { Button } from '../components/ui';
import { CtaSection } from './home/CtaSection';
import { HowItWorksSection } from './home/HowItWorksSection';
import './home/home.css';
import './public.css';

export function HowItWorksPage() {
  return (
    <>
      <PageHero
        badge="How it works"
        title="How UGENTIX works"
        description="UGENTIX is planned to work in four steps. The screens in this demo show the steps with demo data only. No real simulation runs yet."
        actions={<><Button to="/signup" size="lg">Get Started</Button><Button to="/product" size="lg" variant="secondary">See the Product</Button></>}
      />
      <HowItWorksSection />
      <CtaSection />
    </>
  );
}
