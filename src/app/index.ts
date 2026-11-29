import { applyNightMode } from '../features/night';
import '../panel/argus-panel';
import '../panel/argus-card';
import{applyMediaClient}from'../features/media/client';
import{applySecurityClient}from'../features/security/client';
import{applyPremiumExperience}from'../features/premium';
import { applyMotionSystem } from '../features/motion';
import { applyStableInstancesRender } from '../features/render/stable';
import { applyV2050AlarmVisuals } from '../features/render/alarm';
import { applyMoreInfoHook } from '../features/more-info/hook';


import type{ArgusPanelConstructor}from'../core/panel';

 export function applyArgusFrontend(value?:CustomElementConstructor|undefined):void{
   if(!value) value = customElements.get('argus-panel-v2018');
  const C=value as ArgusPanelConstructor|undefined;
  if(!C||C.__argusTypedFrontend)return;
  C.__argusTypedFrontend=true;
  applySecurityClient(C);
  applyMediaClient(C);
  applyPremiumExperience(C);
   applyMotionSystem(C);
   applyStableInstancesRender(C);
   applyV2050AlarmVisuals(C);
   applyMoreInfoHook(C);
  (C.prototype as any)._preloadArgusDashboard = function () {
    void import('./dashboard').then(module => {
      if (!this.classList.contains('argus-perf-essential') && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
        return module.preloadSecurityEmblem();
      }
    }).catch(() => {});
    void import('../features/profile/dialog').catch(() => {});
  };
  (C.prototype as any)._prepareArgusDashboard = async function () {
    const { installDashboard } = await import('./dashboard');
    installDashboard(C, this);
  };
  applyNightMode(C);
 }
