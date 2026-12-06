import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {createRequire} from 'node:module';
import {execFileSync} from 'node:child_process';
const ROOT=process.cwd(), NM='C:/Users/zahed/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE_MODULES=NM;
const require=createRequire(path.join(NM,'entry.cjs'));
const {Presentation,PresentationFile}=await import(pathToFileURL(require.resolve('@oai/artifact-tool')).href);
const SKILL='C:/Users/zahed/.codex/plugins/cache/openai-primary-runtime/presentations/26.1205.12249/skills/presentations';
const {finalizePresentation,makeSpeakerNotesParagraphs,applyPresentationChartFont}=await import(pathToFileURL(SKILL+'/container_tools/artifact_tool_utils.mjs'));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(SKILL+'/container_tools/native_layout_slots.mjs'));
await fs.mkdir(path.join(ROOT,'target/meeting-build'),{recursive:true});
const BUILD=await fs.mkdtemp(path.join(ROOT,'target/meeting-build/research-update-')),OUT=path.join(BUILD,'validated');
await fs.mkdir(OUT,{recursive:true});
const data=async f=>JSON.parse(await fs.readFile(path.join(ROOT,'results/predictor_investigation',f),'utf8'));
const a=await data('rnd_lad_stable_recheck/results.json'),b=await data('rnd_lad_stable_fixed_days/results.json'),sel=await data('step_selection_validation/summary.json');
const scores=[a.rows.find(r=>r.size===4).scores,...b.rows.filter(r=>r.size===4).map(r=>({...r.models,ols:r.models.ols10}))];
const C={bg:'#F7F8F4',navy:'#172F3A',teal:'#008574',gray:'#59707B',blue:'#456C80',gold:'#D89A38',light:'#DCE7E2'};
const p=Presentation.create({slideSize:{width:1280,height:720}});
const font='Arial',blank={style:'solid',fill:'none',width:0};
function box(s,name,text,x,y,w,h,size=20,color=C.navy,bold=false){const z=s.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:blank});z.text=text;z.text.style={fontFamily:font,fontSize:size+'pt',color,bold,insets:0,verticalAlignment:'top',autoFit:'none'};return z;}
function rect(s,x,y,w,h,color){return s.shapes.add({name:'Accent',geometry:'rect',position:{left:x,top:y,width:w,height:h},fill:color,line:blank});}
const master=p.masters.add('Research body');
addSlideNumber(master,{position:{left:1175,top:673,width:40,height:22},style:{fontFamily:font,fontSize:'11pt',color:C.gray,alignment:'right',insets:0}});
const layout=p.layouts.add('Research update');layout.setParentLayoutId(master.id);
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:44,width:1150,height:62},style:{fontFamily:font,fontSize:'32pt',bold:true,color:C.navy,insets:0}});
const subSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:64,top:117,width:1150,height:66},style:{fontFamily:font,fontSize:'18pt',color:C.gray,insets:0}});
const sourceSlot=defineLayoutSlot(layout,{name:'Source footnote',type:'body',index:2,position:{left:64,top:672,width:1080,height:32},style:{fontFamily:font,fontSize:'10pt',italic:true,color:C.gray,insets:0}});
const scripts=[];
function notes(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});scripts.push(cues[0]);}
function slide(title,subtitle,source){const s=p.slides.add({layoutId:layout.id});s.background.fill=C.bg;fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,subSlot,subtitle);fillLayoutSlot(s,sourceSlot,source);return s;}
function chart(s,categories,series,x,y,w,h,max,format='0.00'){
 const z=s.charts.add('bar',{position:{left:x,top:y,width:w,height:h},categories,series,barOptions:{direction:'column',grouping:'clustered',gapWidth:110,overlap:0},hasLegend:true,legend:{position:'top',textStyle:{typeface:font,fontSize:'15pt',fill:C.navy}},chartFill:C.bg,chartLine:blank,plotAreaFill:C.bg,plotAreaLine:blank,xAxis:{textStyle:{typeface:font,fontSize:'15pt',fill:C.navy},line:{style:'solid',fill:C.light,width:1}},yAxis:{min:0,max,numberFormatCode:format,textStyle:{typeface:font,fontSize:'13pt',fill:C.gray},majorGridlines:{style:'solid',fill:C.light,width:1}},dataLabels:{showValue:true,showCategoryName:false,showSeriesName:false,showLegendKey:false,showPercent:false,showBubbleSize:false,position:'outEnd',numberFormatCode:format,numberFormatSourceLinked:false,textStyle:{typeface:font,fontSize:'14pt',fill:C.navy}}});applyPresentationChartFont(z,{fontFamily:font});return z;
}
// Plain academic cover matches the prior meeting's restrained design.
let s=p.slides.add();s.background.fill=C.bg;
rect(s,64,96,72,8,C.teal);
box(s,'Kicker','COE 619  /  RESEARCH PROGRESS',64,138,1100,40,17,C.teal,true);
box(s,'Title','Energy-aware predictive\nVM consolidation',64,213,1145,180,42,C.navy,true);
box(s,'Subtitle','A focused update on forecasting and VM selection',64,417,1100,58,23,C.gray);
box(s,'Presenter','Zahid Alabadllah\nAdvisor: Dr. Mohamed Faten Zhani',64,518,1100,70,18,C.navy);
const date=box(s,'Date','7 December 2026',64,626,900,35,17,C.gray);date.text.italic=true;
notes(s,['I have a short update on two parts of the project: improving the CPU forecast and testing how to use it when choosing a VM to migrate. These are selected research results, rather than the full experiment history.'],['Prepared 6 December 2026 for the planned 7 December discussion. Project title and identity from project records.']);
s=slide('From host-level OLS to a per-VM LAD–AR(1) blend','Why change the forecast?','Source: COE619 PR2 predictor and subsequent forecast experiments');
box(s,'Panel heading','PR2: host-level OLS',64,210,520,48,24,C.navy,true);
rect(s,64,266,520,2,C.light);
box(s,'Previous approach','Ordinary least squares fits a line through ten recent host CPU readings and extends it five minutes.\n\nSquaring the errors gives large misses more influence. VM moves also change the mix of work on each host.',64,299,520,255,20,C.navy);
box(s,'Panel heading','New: forecast each VM',682,210,532,48,24,C.navy,true);
rect(s,682,266,532,2,C.light);
box(s,'New approach','Predict CPU use five minutes ahead for each VM.\n\nAdd those predictions to estimate how much CPU the server will need. Each VM keeps its history when it moves.',682,299,532,255,20,C.navy);
box(s,'Definitions','Before: combine CPU use, then forecast. Now: forecast each VM first, then combine.',64,576,1150,65,18,C.teal,true);
notes(s,["The old model forecast the server's total CPU use. The new model makes a forecast for each VM and adds them up. Picture two VMs on one server. Each has a file that tells the simulator how much CPU it needs every five minutes. Before, I forecast from the server's recorded total. Now I forecast each VM's CPU demand first, then add the two forecasts. The files stay separate."],['src/main/java/kfupm/coe619/PredictiveLinearRegressionPolicy.java; scripts/research/CpuLadModel.java; scripts/research/CpuForecastBlend.java']);
s=slide('How the LAD–AR(1) blend predicts CPU','Estimate the next five-minute reading for each VM, then add the VM forecasts by host','Source: COE619 LAD model, forecast blend and VM history implementation');
const items=[
 ['Per VM','Forecast each virtual machine\nseparately using its own CPU\nreadings, five minutes apart.'],
 ['LAD–AR(1) fit','AR(1): use current CPU to\npredict the next reading.\nLAD: find the line with the\nsmallest total size of misses.'],
 ['Blend','Pick one share that gives the\nsmallest total miss across\nrecent forecasts. That share\ncan change each time.']
];
items.forEach((v,i)=>{const x=64+i*392;box(s,'Step '+i,'0'+(i+1),x,224,340,40,23,C.teal,true);box(s,'Panel heading',v[0],x,277,355,40,22,C.navy,true);rect(s,x,325,340,2,C.light);box(s,'Explanation '+i,v[1],x,345,355,125,18,C.navy);});
box(s,'Worked example','CPU now: 60%. Model says: 70%. Predicted rise: 10 percentage points.\nIf the chosen share is half, add 5 points to 60%. Final forecast: 65%.',64,475,1150,87,19,C.navy,true);
box(s,'Conclusion','The share can range from none to all. With too little history, use the current CPU reading.',64,584,1150,55,19,C.teal,true);
notes(s,[
 "Per VM means I forecast each virtual machine separately. AR(1), or first-order autoregression, learns from pairs of past readings and uses the latest measured reading to predict the next. LAD, or least absolute deviations, fits the line with the smallest total miss. The blend uses past results to decide how much of the predicted change to keep. Say CPU is at 60% and the model predicts 70%. If half the rise worked best on recent examples, my forecast is 65%. That share can change.",
 'Each virtual machine gets its own five-minute forecast. AR(1) uses the current CPU reading to predict the next. LAD chooses the line with the smallest total size of misses. Then we start at the current reading and keep the share of the model’s predicted change that would have worked best on past readings. If CPU is 60% now and the model predicts 70%, keeping half of the 10-point rise gives a 65% forecast. Half is just an example. We pick one share for each VM using the total size of the misses across its recent forecasts. It can range from none to all and can change each time.',
 'At runtime, take the current CPU fraction and walk back through consecutive five-minute bins in that VM’s own observed history. Fit next CPU = intercept + slope × current CPU on up to 20 completed reading pairs. The fit minimizes the sum of absolute errors. For tied fits within numerical tolerance, prefer the slope closest to zero. Clip its forecast to 0–100%.',
 'The final estimate is current CPU + w × (LAD estimate − current CPU). Choose w between zero and one to minimize past absolute blend errors. The code takes a weighted median of (actual change)/(LAD-predicted change), weighted by the magnitude of each LAD-predicted change. It uses up to 20 eligible past pairs after the initial fit history. If fewer than 10 eligible time pairs are available for the blend, or none propose a meaningful change, use current CPU.',
 'For example, CPU is at 60% now and the fitted model says 70%, so it expects a rise of 10 percentage points. If past comparisons favor keeping half the predicted change, we add five points and predict 65%. Half is just an example. The model compares past predictions with what actually happened and picks the share that gave the smallest total misses. Keeping none predicts 60%. Keeping all predicts 70%. The policy sums VM forecasts in capacity units for a host or proposed placement. The selection test on the backup slide separately asks which VM to move.',
 'On the tested real traces the average error was lower. The original OLS still performed better on our synthetic day/night case, which is one reason to keep both methods in the evaluation.'
],['src/main/java/kfupm/coe619/PredictiveLinearRegressionPolicy.java; scripts/research/CpuLadModel.java; scripts/research/CpuForecastBlend.java; scripts/research/UnderloadReservationPlanner.java']);
s=slide('Lower average forecast error on three tested days','2026 evaluation using archived Bitbrains CPU traces from 1–3 September 2013','Source: Bitbrains Rnd workload archive. Each result pools CPU forecasts for groups of four VMs.');
box(s,'Panel heading','Average absolute error (CPU percentage points)',64,195,1100,35,17,C.navy);
chart(s,['1 September','2 September','3 September'],[{name:'Original OLS',values:scores.map(x=>Number(x.ols.mae_pp.toFixed(12))),fill:C.blue},{name:'Same as current CPU',values:scores.map(x=>Number(x.persistence.mae_pp.toFixed(12))),fill:C.gold},{name:'LAD–AR(1) blend',values:scores.map(x=>Number(x.blend.mae_pp.toFixed(12))),fill:C.teal}],64,245,1130,320,.7,'0.000');
box(s,'Interpretation','Yellow: predict the same CPU five minutes later. If CPU is 60% now, predict 60%.\nLower bars mean smaller average misses.',64,577,1130,72,18,C.navy);
notes(s,['Blue is the original ordinary least squares forecast. Yellow is the simplest baseline, called persistence: if CPU is 60% now, predict 60% in five minutes. Green is the new per-VM blend. Each bar shows the average size of the miss in CPU percentage points. Lower is better.','For example, predicting 60% when actual CPU is 62% gives an absolute error of two percentage points. The chart averages absolute differences for fixed groups of four VMs. It does not directly measure energy savings.','The CPU readings were recorded in September 2013. I ran this evaluation in 2026 using the archived readings, so all models face the same real workload. The chart uses all three days from the checked cohort, with 76 complete VMs on September 1 and 74 on each following day. The two grouping views overlap and are not independent datasets.','The original first-use September results survived a numerical tie-breaking repair. The values shown are repair rechecks of examined data, not new independent validation. Average error also improved 4.1–6.4% versus the previous blend across the four- and eight-VM views. Some RMSE results worsened; OLS remains stronger on the synthetic day/night case.'],['results/predictor_investigation/rnd_lad_stable_recheck/results.json: rows size4, scores ols/persistence/blend.mae_pp','results/predictor_investigation/rnd_lad_stable_fixed_days/results.json: rows size4, models ols10/persistence/blend.mae_pp']);
s=slide('Next: make the energy benefit consistent','Test whether a better forecast can help keep servers off longer','Source: COE619 research checkpoint, 6 December 2026');
box(s,'Panel heading','Completed checkpoint',64,230,520,45,25,C.navy,true);rect(s,64,286,520,2,C.light);
box(s,'Completed','Lower average forecast error on the three days shown.\n\nThe forecast now informs VM selection.',64,321,520,230,21,C.navy);
box(s,'Panel heading','Next experiment',690,230,520,45,25,C.navy,true);rect(s,690,286,520,2,C.light);
box(s,'Next','Test whether the move keeps a server off longer.\n\nAgree how much CPU work loss is acceptable.',690,321,520,230,21,C.navy);
box(s,'Closing','For discussion: how much CPU work loss is acceptable for an energy saving?',64,597,1150,50,20,C.teal,true);
notes(s,['This is the stopping point I wanted to show today: the predictor is more accurate on the tested real data, it is integrated, and there is a scoped benefit from using forecasts in VM selection. I am not claiming the project is finished.','I will examine whether the selected migration actually allows a host to switch off or avoids another move later. Then I will freeze that decision rule and test it on further workloads.','One question for discussion: which CPU-performance constraint should we use when judging energy savings? The simulator reports CPU work not delivered, but an acceptable threshold needs to match the project evaluation objective.','Further checks, including quiet unused VM groups and synthetic stress cases, show ties or trade-offs. They remain in the research record. These selected slides do not imply that all tested workloads improved. PR2 is unchanged.'],['docs/RESUME_PREDICTOR.md; results/predictor_investigation/step_stress_validation/summary.json; results/predictor_investigation/step_rule_real_holdout/summary.json']);
s=slide('Backup: does the forecast help choose a VM?','December 2026 tests using two sets of PlanetLab CPU recordings from April 2011','Source: COE619 matched VM-selection experiment, fixed 24-hour simulations');
const get=(day,selection)=>sel.rows.find(r=>r.day===day&&r.selection===selection&&r.policy==='LR');
chart(s,['20 April CPU recordings','9 April CPU recordings'],[{name:'Most CPU now',values:['20110420','20110409'].map(d=>get(d,'current').energy_kwh),fill:C.blue},{name:'Largest predicted CPU drop',values:['20110420','20110409'].map(d=>get(d,'decline').energy_kwh),fill:C.teal}],64,293,745,275,25,'0.00');
box(s,'Selection rules','Current CPU: move the VM using the most CPU now. Forecast: move the VM with the largest expected CPU drop.\nBoth rules divide the score by RAM. All VMs here have the same RAM.',64,178,1150,68,16,C.navy);
box(s,'Panel heading','Energy (kWh)',64,263,500,30,17,C.navy);
box(s,'Panel heading','20 April recordings',863,273,330,40,23,C.navy,true);box(s,'Case A result','1.15% less energy\n22% less CPU work loss\n37 fewer migrations',863,321,330,120,20,C.teal);
box(s,'Panel heading','9 April recordings',863,441,330,40,23,C.navy,true);box(s,'Case B result','0.13% more energy\nLower CPU work loss\n15 fewer migrations',863,494,330,120,20,C.gray);
box(s,'Limit','The existing minimum-migration-time rule uses slightly less energy in both cases.',64,593,730,62,17,C.gray);
notes(s,['Here I changed only the VM-selection rule. Both arms use the same LAD predictor, step-based risk limit, best-fit destination ranking and CPU-sharing simulator. Current-CPU selection chooses the VM with the most current demand per unit of RAM. The alternative chooses the largest forecast decline per unit of RAM. VM RAM is equal in these cases.','The two PlanetLab sets use April 20 and April 9, 2011 traces, respectively. They are previously examined development cases, not fresh validation. The first case is a scoped energy benefit from using forecasts in VM selection. The second case shows the trade-off, so this is not a universal win.','CPU work loss is the fraction of requested simulated CPU work that was not delivered. It includes contention and migration effects. It is our continuous work metric, not an application response-time guarantee or published PDM. Heavy A loss falls from 0.01148296147% to 0.008965886225%, about21.92% relative. Heavy B loss falls from0.006981526755% to0.006360058712%.','Current selection is an experimental comparator, not THR or IQR. The existing minimum-migration-time choice uses slightly less energy in both cases. I have therefore kept the new selection option experimental. All12 policy runs passed physical checks and 97662 forecasts matched independent replay.'],['results/predictor_investigation/step_selection_validation/summary.json: rows LR, selections current and decline','results/predictor_investigation/fluid_cpu/step_forecast_summary.json: existing minimum-migration-time comparator']);
for(let i=0;i<p.slides.items.length;i++){const img=await p.export({slide:p.slides.items[i],format:'png',scale:1});await fs.writeFile(path.join(BUILD,`slide-${i+1}.png`),new Uint8Array(await img.arrayBuffer()));}
const draft=path.join(BUILD,'candidate.pptx');await(await PresentationFile.exportPptx(p)).save(draft);
await fs.writeFile(path.join(BUILD,'Speaking_Notes.txt'),'QUICK SPEAKING SCRIPT\nDetailed explanations and sources are inside the PowerPoint notes.\n\n'+scripts.map((x,i)=>`SLIDE ${i+1}\n${x}`).join('\n\n')+'\n');
const annotated=path.join(BUILD,'annotated-4.pptx');
execFileSync('C:/Users/zahed/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',[path.join(ROOT,'docs/meetings/2026-12-07_Research_Update/chart_sources.py'),draft,annotated],{stdio:'inherit'});
const final=path.join(OUT,'COE619_Research_Progress.pptx');
await finalizePresentation({workspaceDir:ROOT,candidatePath:annotated,finalPath:final,pythonExecutable:'C:/Users/zahed/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe',integrityValidatorPath:SKILL+'/container_tools/inspect_presentation_package_integrity.py',layoutValidatorPath:SKILL+'/container_tools/inspect_presentation_layout_geometry.py',layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry'],explicitTotalSlideCount:6,requiredNativeChartOwnerSlides:[4,6],fontPolicy:{basis:'design',families:['Arial']},verifyArtifactToolImport:true,receiptPath:path.join(BUILD,'validation.json')});
console.log(final);
