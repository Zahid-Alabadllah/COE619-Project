package kfupm.coe619;

import java.util.*;
import org.cloudsimplus.allocationpolicies.migration.VmAllocationPolicyMigrationAbstract;
import org.cloudsimplus.hosts.Host;
import org.cloudsimplus.vms.Vm;

/** Research-only numeric reservations: never create or destroy a physical VM while planning. */
public final class UnderloadReservationPlanner {
    private UnderloadReservationPlanner() { }
    private static final Map<Vm, VmForecast> learners = new IdentityHashMap<>();
    private static Object learnerSimulation;
    private static final class VmForecast {
        final PredictiveLinearRegressionPolicy.RobustPairs model = new PredictiveLinearRegressionPolicy.RobustPairs();
        int processed;
        double previousTime=Double.NaN, previousValue, previousRaw;
        double forecast(Vm vm, double now) {
            var points=ConsolidationExperiment.vmDemandObservations(vm);
            while(processed<points.size() && points.get(processed).time()<now-1e-6) {
                var p=points.get(processed++);
                if(Double.isFinite(previousTime) && Math.abs(p.time()-previousTime-300)<=1)
                    model.observe(p.time(),previousValue,p.fraction(),previousRaw);
                var prediction=model.predict(p.time(),p.fraction());
                previousTime=p.time();previousValue=p.fraction();previousRaw=prediction[0];
            }
            double latest=Boolean.getBoolean("coe619.fluidCpu")?ConsolidationExperiment.rawVmDemand(vm,now)/vm.getTotalMipsCapacity():vm.getCpuPercentRequested();
            double[] output=model.predict(now,latest);
            System.out.printf(java.util.Locale.ROOT,"VM_GROUP_FORECAST time=%s vm=%d latest=%s raw=%s forecast=%s processed=%d lastPast=%s%n",
                now,vm.getId(),latest,output[0],output[1],processed,previousTime);
            return output[1]*vm.getTotalMipsCapacity();
        }
    }
    private static final class Room {
        double reservedCpu, allocatedCpu, demandCpu;
        long ram, bw, storage;
        final List<Vm> members=new ArrayList<>();
        Room(Host host) {
            members.addAll(host.getVmList());
            reservedCpu = host.getVmList().stream().mapToDouble(Vm::getTotalCpuMipsRequested).sum();
            allocatedCpu = Boolean.getBoolean("coe619.fluidCpu")?host.getCpuMipsUtilization():host.getVmList().stream().mapToDouble(host::getTotalAllocatedMipsForVm).sum();
            if (Boolean.getBoolean("coe619.underloadDemandAdmission"))
                demandCpu = host.getVmList().stream().mapToDouble(UnderloadReservationPlanner::demand).sum();
            ram = host.getRam().getAvailableResource();
            bw = host.getBw().getAvailableResource();
            storage = host.getStorage().getAvailableResource();
        }
        Room(Room original) {
            members.addAll(original.members);
            reservedCpu=original.reservedCpu; allocatedCpu=original.allocatedCpu; demandCpu=original.demandCpu;
            ram=original.ram; bw=original.bw; storage=original.storage;
        }
        void reserve(Vm vm) {
            members.add(vm);
            reservedCpu += vm.getTotalCpuMipsRequested();
            allocatedCpu += Boolean.getBoolean("coe619.fluidCpu")?demand(vm):vm.getTotalCpuMipsRequested();
            if (Boolean.getBoolean("coe619.underloadDemandAdmission")) demandCpu += demand(vm);
            ram -= vm.getRam().getCapacity(); bw -= vm.getBw().getCapacity();
            storage -= vm.getStorage().getCapacity();
        }
    }
    private static double demand(Vm vm) {
        if(Boolean.getBoolean("coe619.fluidCpu"))return ConsolidationExperiment.rawVmDemand(vm,vm.getSimulation().clock());
        return vm.getCpuPercentRequested() * vm.getTotalMipsCapacity();
    }
    static boolean recentDemandFits(Host host, Collection<Vm> group, int steps) {
        return recentDemandFits(host, group, steps, false);
    }

    private static boolean recentDemandFits(Host host, Collection<Vm> group, int steps, boolean allowOneOutlier) {
        double now = host.getSimulation().clock();
        boolean usedAllowance = false;
        for (int offset = 1; offset <= steps; offset++) {
            double time = now - 300.0 * offset;
            if (time < 0) return false;
            double total = group.stream().mapToDouble(vm -> ConsolidationExperiment.rawVmDemand(vm, time)).sum();
            // The oldest reading is a weaker indication of current demand.
            double historicalLimit = host.getTotalMipsCapacity();
            if (steps == 7 && offset == steps && Boolean.getBoolean("coe619.relaxOldestDemand"))
                historicalLimit *= 1.05;
            if (total > historicalLimit) {
                if (!allowOneOutlier || usedAllowance || total > 1.05 * historicalLimit) return false;
                usedAllowance = true;
            }
        }
        return true;
    }

    private static boolean eligibleSource(VmAllocationPolicyMigrationAbstract policy, Host host, Room room) {
        if(Boolean.getBoolean("coe619.globalPacking"))return true;
        double capacity=host.getTotalMipsCapacity();
        double current=(Boolean.getBoolean("coe619.underloadDemandSources")?room.demandCpu:room.reservedCpu)/capacity;
        double threshold=policy.getUnderUtilizationThreshold();
        if(current<threshold)return true;
        if(!Boolean.getBoolean("coe619.earlySourceForecast") || !(policy instanceof PredictiveLinearRegressionPolicy))return false;
        double predicted=0;
        for(Vm vm:room.members)predicted+=learners.computeIfAbsent(vm,ignored->new VmForecast()).forecast(vm,host.getSimulation().clock());
        predicted/=capacity;
        System.out.printf(java.util.Locale.ROOT,"SOURCE_FORECAST time=%s host=%d current=%s forecast=%s threshold=%s early=%s%n",
            host.getSimulation().clock(),host.getId(),current,predicted,threshold,predicted<threshold);
        return predicted<threshold;
    }
    private static boolean transferring(Host host) {
        return !host.getVmsMigratingIn().isEmpty() || !host.getVmsMigratingOut().isEmpty();
    }
    public static double riskForecast(Vm vm, Host host) {
        if ("forecast_plan".equals(System.getProperty("coe619.destinationRanking"))
            && "current".equals(System.getProperty("coe619.riskMode"))) return demand(vm);
        if(learnerSimulation!=host.getSimulation()) {learners.clear();learnerSimulation=host.getSimulation();}
        if(System.getProperty("coe619.riskMode","").startsWith("blend")) {
            double now=host.getSimulation().clock();
            double latest=ConsolidationExperiment.rawVmDemand(vm,now)/vm.getTotalMipsCapacity();
            List<Double> values=new ArrayList<>();values.add(latest);long lastBin=(long)Math.floor(now/300);
            var history=ConsolidationExperiment.vmDemandObservations(vm);
            for(int i=history.size()-1;i>=0;i--){var p=history.get(i);
                if(p.time()>=now-1e-6)continue;
                long bin=(long)Math.floor(p.time()/300);
                if(bin>=lastBin)continue;
                if(lastBin-bin!=1)break;
                values.add(p.fraction());lastBin=bin;
            }
            Collections.reverse(values);double[] input=values.stream().mapToDouble(Double::doubleValue).toArray();
            double estimate=CpuForecastBlend.predict(input,System.getProperty("coe619.riskMode","").equals("blend_cautious"));
            System.out.printf(java.util.Locale.ROOT,"VM_BLEND_FORECAST time=%s vm=%d estimate=%s alignment=trace_bins samples=%s%n",now,vm.getId(),estimate,java.util.Arrays.toString(input).replace(" ",""));
            return estimate*vm.getTotalMipsCapacity();
        }
        // Non-causal ideal-information diagnostic, not an optimal-energy bound
        // or a proposed predictor.
        if(System.getProperty("coe619.riskMode","").equals("oracle_diagnostic"))
            return ConsolidationExperiment.rawVmDemand(vm,host.getSimulation().clock()+300<86400
                ?host.getSimulation().clock()+300:host.getSimulation().clock());
        if(System.getProperty("coe619.riskMode","").startsWith("persistence_"))
            return ConsolidationExperiment.rawVmDemand(vm,host.getSimulation().clock());
        if(System.getProperty("coe619.riskMode","").startsWith("trend")) {
            double now=host.getSimulation().clock();
            double latest=ConsolidationExperiment.rawVmDemand(vm,now)/vm.getTotalMipsCapacity();
            List<double[]> samples=new ArrayList<>();samples.add(new double[]{now,latest});
            var observed=ConsolidationExperiment.vmDemandObservations(vm);
            for(int i=observed.size()-1;i>=0 && samples.size()<10;i--) {
                var point=observed.get(i);
                if(point.time()<now-1e-6 && samples.get(samples.size()-1)[0]-point.time()>=300-1e-6)
                    samples.add(new double[]{point.time(),point.fraction()});
            }
            double estimate=latest;
            if(samples.size()==10) {
                double mt=0,mu=0;for(var p:samples){mt+=p[0];mu+=p[1];}mt/=10;mu/=10;
                double covariance=0,variance=0;for(var p:samples){covariance+=(p[0]-mt)*(p[1]-mu);variance+=(p[0]-mt)*(p[0]-mt);}
                estimate=Math.max(0,Math.min(1,mu+(variance>0?covariance/variance:0)*(now+300-mt)));
            }
            String input=samples.stream().map(p->p[0]+":"+p[1]).collect(java.util.stream.Collectors.joining(";"));
            System.out.printf(java.util.Locale.ROOT,"VM_TREND_FORECAST time=%s vm=%d estimate=%s samples=%s%n",now,vm.getId(),estimate,input);
            return estimate*vm.getTotalMipsCapacity();
        }
        return learners.computeIfAbsent(vm,ignored->new VmForecast()).forecast(vm,host.getSimulation().clock());
    }
    private static double pastTrend(List<ConsolidationExperiment.VmDemandPoint> points,int issueIndex) {
        if(System.getProperty("coe619.riskMode","").startsWith("persistence_"))return points.get(issueIndex).fraction();
        var latest=points.get(issueIndex);List<ConsolidationExperiment.VmDemandPoint> window=new ArrayList<>();window.add(latest);
        for(int i=issueIndex-1;i>=0 && window.size()<10;i--)
            if(window.get(window.size()-1).time()-points.get(i).time()>=300-1e-6)window.add(points.get(i));
        if(window.size()<10)return latest.fraction();
        double mt=0,mu=0;for(var p:window){mt+=p.time();mu+=p.fraction();}mt/=10;mu/=10;
        double xy=0,xx=0;for(var p:window){xy+=(p.time()-mt)*(p.fraction()-mu);xx+=(p.time()-mt)*(p.time()-mt);}
        return Math.max(0,Math.min(1,mu+(xx>0?xy/xx:0)*(latest.time()+300-mt)));
    }
    public static double groupRiskForecast(Host host,Collection<Vm> members) {
        List<Vm> ordered=members.stream().distinct().sorted(Comparator.comparingLong(Vm::getId)).toList();
        double point=0,nominal=0;for(Vm vm:ordered){point+=riskForecast(vm,host);nominal+=vm.getTotalMipsCapacity();}
        if(!Set.of("trend_guard","persistence_guard","trend_q90","persistence_q90").contains(System.getProperty("coe619.riskMode","")) || ordered.isEmpty())return point;
        List<Double> residuals=new ArrayList<>();
        List<List<ConsolidationExperiment.VmDemandPoint>> histories=ordered.stream().map(ConsolidationExperiment::vmDemandObservations).toList();
        double now=host.getSimulation().clock(),margin=0,newest=Double.NaN;int count=0;
        var reference=histories.get(0);
        for(int j=reference.size()-1;j>0 && count<20;j--) {
            double target=reference.get(j).time();if(target>=now-1e-6)continue;
            double error=0;boolean available=true;
            for(int v=0;v<ordered.size();v++) {
                var points=histories.get(v);int match=-1;
                for(int k=points.size()-1;k>0;k--)if(points.get(k).time()==target){match=k;break;}
                if(match<1 || Math.abs(points.get(match).time()-points.get(match-1).time()-300)>1){available=false;break;}
                error+=ordered.get(v).getTotalMipsCapacity()*(points.get(match).fraction()-pastTrend(points,match-1));
            }
            if(available){residuals.add(error);margin=Math.max(margin,error);count++;if(!Double.isFinite(newest))newest=target;}
        }
        if(count>=10 && System.getProperty("coe619.riskMode","").endsWith("_q90")) {
            Collections.sort(residuals);
            margin=Math.max(0,residuals.get((int)Math.ceil(.90*count)-1));
        }
        if(count<10)margin=0;
        double bound=Math.min(nominal,point+margin);
        String ids=ordered.stream().map(vm->Long.toString(vm.getId())).collect(java.util.stream.Collectors.joining(";"));
        System.out.printf(java.util.Locale.ROOT,"GROUP_FORECAST_RISK time=%s host=%d vms=%s point=%s margin=%s bound=%s pairs=%d newest=%s%n",now,host.getId(),ids,point,margin,bound,count,newest);
        return bound;
    }
    private static boolean futureFits(VmAllocationPolicyMigrationAbstract policy,Host host,Collection<Vm> members,Vm candidate, boolean evacuation) {
        if(!(policy instanceof ResearchRiskPolicy) || System.getProperty("coe619.riskMode","current").equals("current"))return true;
        if(Boolean.getBoolean("coe619.forecastEvacuationOnly")
            && (!evacuation || System.getProperty("coe619.destinationRanking","power").startsWith("forecast")))return true;
        Set<Vm> unique=Collections.newSetFromMap(new IdentityHashMap<>());unique.addAll(members);unique.add(candidate);
        double future=groupRiskForecast(host,unique);
        future/=host.getTotalMipsCapacity();
        double limit=((ResearchRiskPolicy)policy).forecastRiskThreshold(host,unique);
        boolean safe=future<=limit;
        System.out.printf(java.util.Locale.ROOT,"DESTINATION_RISK time=%s host=%d vm=%d forecast=%s accepted=%s threshold=%s evacuation=%s%n",host.getSimulation().clock(),host.getId(),candidate.getId(),future,safe,limit,evacuation);
        return safe;
    }
    public static double prospectiveRawCpu(VmAllocationPolicyMigrationAbstract policy,Host host,Vm candidate,Vm temporary) {
        double fraction=ConsolidationExperiment.prospectiveRawCpu(policy,host,candidate,temporary);
        if(!Double.isFinite(fraction))return fraction;
        List<Vm> members=new ArrayList<>(host.getVmList());members.addAll(host.getVmsMigratingIn());members.removeIf(vm->vm==temporary);
        return futureFits(policy,host,members,candidate,false)?fraction:Double.POSITIVE_INFINITY;
    }
    /** Returns whether an eligible underloaded source was found. Map updates are atomic on success. */
    public static boolean plan(VmAllocationPolicyMigrationAbstract policy, Set<Host> overloaded,
                               Map<Vm, Host> existing) {
        validatePlacement(policy);
        if((Boolean.getBoolean("coe619.vmGroupAdmission") || Boolean.getBoolean("coe619.earlySourceForecast")) && learnerSimulation!=policy.getDatacenter().getSimulation()) {
            learners.clear();learnerSimulation=policy.getDatacenter().getSimulation();
        }
        boolean audit=Boolean.getBoolean("coe619.auditPlanning");
        String before=audit?physicalState(policy):null;
        try {
            if(policy instanceof ResearchRiskPolicy && System.getProperty("coe619.destinationRanking").equals("forecast_plan"))
                return planByPoweredTime(policy,overloaded,existing);
            return planInternal(policy,overloaded,existing,Host.NULL,true);
        }
        finally {
            if(audit) {
                if(!before.equals(physicalState(policy))) throw new IllegalStateException("Underload planning changed physical state");
                System.out.printf(java.util.Locale.ROOT,"PLAN_STATE_AUDIT time=%.6f unchanged=true%n",policy.getDatacenter().getSimulation().clock());
            }
        }
    }
    private static void validatePlacement(VmAllocationPolicyMigrationAbstract policy) {
        Map<Vm,Integer> counts=new IdentityHashMap<>();
        for(Host host:policy.getDatacenter().getHostList()) {
            if(Boolean.getBoolean("coe619.fluidCpu")) {
                for(Vm vm:host.getVmsMigratingOut())
                    if(!vm.isInMigration() || vm.getHost()!=host)throw new IllegalStateException("Stale outgoing migration roster time="+host.getSimulation().clock()+" vm="+vm.getId()+" source="+host.getId()+" owner="+vm.getHost().getId()+" flag="+vm.isInMigration()+" incoming="+policy.getDatacenter().getHostList().stream().filter(h->h.getVmsMigratingIn().contains(vm)).map(Host::getId).toList());
            }
            Set<Vm> unique=Collections.newSetFromMap(new IdentityHashMap<>());
            for(Vm vm:host.getVmList()) {
                if(!unique.add(vm)) throw new IllegalStateException("Duplicate VM within physical host before planning");
                counts.merge(vm,1,Integer::sum);
                if(vm.getHost()!=host && !host.getVmsMigratingIn().contains(vm))
                    throw new IllegalStateException("VM belongs to a different physical host before planning");
            }
        }
        for(var entry:counts.entrySet()) {
            if(entry.getValue()>1 && !entry.getKey().isInMigration())
                throw new IllegalStateException("VM appears on multiple hosts without migration before planning vm="+entry.getKey().getId()+" owner="+entry.getKey().getHost().getId()+" locations="+policy.getDatacenter().getHostList().stream().filter(h->h.getVmList().contains(entry.getKey())).map(h->h.getId()+":in="+h.getVmsMigratingIn().contains(entry.getKey())+":out="+h.getVmsMigratingOut().contains(entry.getKey())).toList());
        }
    }
    private static String physicalState(VmAllocationPolicyMigrationAbstract policy) {
        StringBuilder s=new StringBuilder();
        Set<Vm> all=Collections.newSetFromMap(new IdentityHashMap<>());
        for(Host host:policy.getDatacenter().getHostList()) {
            s.append("H").append(host.getId()).append(':').append(host.isActive()).append(':')
             .append(host.getRam().getAvailableResource()).append(':').append(host.getBw().getAvailableResource())
             .append(':').append(host.getStorage().getAvailableResource());
            for(Vm vm:host.getVmList()) {s.append("V").append(System.identityHashCode(vm));all.add(vm);}
            for(Vm vm:host.getVmsMigratingIn()) {s.append("I").append(System.identityHashCode(vm));all.add(vm);}
            for(Vm vm:host.getVmsMigratingOut()) {s.append("O").append(System.identityHashCode(vm));all.add(vm);}
            for(var pe:host.getPeList())s.append("PE").append(pe.getStatus()).append(':').append(pe.getPeProvisioner().getAvailableResource());
        }
        // Identity iteration order is stable while this set is not mutated, but rebuilding it need not be.
        List<Vm> ordered=new ArrayList<>(all);ordered.sort(Comparator.comparingLong(Vm::getId));
        for(Vm value:ordered) {
            var vm=(org.cloudsimplus.vms.VmSimple)value;
            s.append("VM").append(vm.getId()).append(':').append(vm.getHost().getId()).append(':')
             .append(vm.isCreated()).append(':').append(vm.isInMigration()).append(':').append(vm.getStartTime())
             .append(':').append(vm.getRequestedMips().pes()).append(':').append(vm.getRequestedMips().totalMips())
             .append(':').append(vm.getAllocatedMips().pes()).append(':').append(vm.getAllocatedMips().totalMips())
             .append(':').append(vm.getBroker().getVmExecList().contains(vm));
        }
        return s.toString();
    }
    private static Object paybackSimulation;
    private static final Deque<Double> offTimes = new ArrayDeque<>();

    private static void observePower(VmAllocationPolicyMigrationAbstract policy) {
        var simulation = policy.getDatacenter().getSimulation();
        if (simulation == paybackSimulation) return;
        paybackSimulation = simulation;
        offTimes.clear();
        for (Host host : policy.getDatacenter().getHostList()) {
            double[] start = {Double.NaN};
            host.addOnShutdownListener(event -> start[0] = simulation.clock());
            host.addOnStartupListener(event -> {
                if (Double.isFinite(start[0])) {
                    double duration = simulation.clock() - start[0];
                    offTimes.addLast(duration);
                    if (offTimes.size() > 10) offTimes.removeFirst();
                    System.out.printf("OFF_INTERVAL host=%d start=%s seconds=%s%n", host.getId(), start[0], duration);
                    start[0] = Double.NaN;
                }
            });
        }
    }

    private static boolean hasTwoIntervalsOfDowntime() {
        var history = offTimes.stream().sorted().toList();
        // Use only completed outages. Allow one second for simulator event offsets.
        boolean accept = !history.isEmpty() && history.get((history.size() - 1) / 2) >= 599;
        System.out.printf("DOWNTIME_GATE samples=%d accept=%s%n", history.size(), accept);
        return accept;
    }

    private static boolean paysBack(Map<Vm, Host> existing, Map<Vm, Host> plan, int score, double now) {
        if (existing.equals(plan)) return true;
        var history = offTimes.stream().sorted().toList();
        double typical = history.isEmpty() ? 300 : history.get((history.size()-1)/2);
        double seconds = Math.min(typical, Math.min(300, Math.max(0, 86400-now)));
        double copySeconds = 0;
        for (Vm vm : plan.keySet()) {
            if (!existing.containsKey(vm))
                copySeconds += 8.0 * vm.getRam().getCapacity() / (0.5 * vm.getHost().getBw().getCapacity());
        }
        // Conservative screening allowance per copy, not measured transfer energy.
        double benefit = Math.max(0, -score / 300) * seconds * 175;
        double allowance = copySeconds * 250;
        System.out.printf("PAYBACK time=%s history=%d seconds=%s benefit=%s allowance=%s accept=%s%n",
            now, history.size(), seconds, benefit, allowance, benefit > allowance);
        return benefit > allowance;
    }

    private static boolean planByPoweredTime(VmAllocationPolicyMigrationAbstract policy, Set<Host> overloaded,
                                             Map<Vm, Host> existing) {
        boolean payback = Boolean.getBoolean("coe619.payback");
        if (payback || Boolean.getBoolean("coe619.fourthPayback")) observePower(policy);
        Map<Vm, Host> best = new LinkedHashMap<>(existing);
        boolean found = planInternal(policy,overloaded,best,Host.NULL,false);
        if (!found) return false;
        int baseline = projectedServerSeconds(existing,best);
        int bestScore = baseline;
        boolean tieOnly = Boolean.getBoolean("coe619.forecastTieOnly");
        long bestCount = tieOnly ? emptiedSources(existing, best) : 0;
        boolean fewest = Boolean.getBoolean("coe619.fewestMoves");
        int fewerMoves = 0;
        int forecastTies = 0;
        int unrestrictedScore = baseline;
        boolean lowCost = Boolean.getBoolean("coe619.lowTransferCost");
        boolean forecastPeakTie = Boolean.getBoolean("coe619.forecastPeakTie");
        double busyPeak = Double.parseDouble(System.getProperty("coe619.busyPeakFraction", "0.90"));
        double bestCost = lowCost ? transferCost(existing, best) : 0;
        double bestPeak = forecastPeakTie ? projectedDestinationPeak(best) : 0;
        int tieChanges = 0;
        int evaluated = 1;
        for (Host first : policy.getDatacenter().getHostList()) {
            if (!first.isActive() || first.getVmList().isEmpty() || overloaded.contains(first) || transferring(first)) continue;
            Map<Vm, Host> candidate = new LinkedHashMap<>(existing);
            planInternal(policy,overloaded,candidate,first,false);
            if (candidate.equals(existing)) continue;
            int score = projectedServerSeconds(existing,candidate);
            evaluated++;
            double cost = lowCost ? transferCost(existing, candidate) : 0;
            double peak = forecastPeakTie ? projectedDestinationPeak(candidate) : 0;
            unrestrictedScore = Math.min(unrestrictedScore, score);
            long count = tieOnly ? emptiedSources(existing, candidate) : 0;
            boolean comparePeaks = forecastPeakTie && (!Boolean.getBoolean("coe619.largeBatchPeakTie")
                || (candidate.size() - existing.size() >= 4 && best.size() - existing.size() >= 4));
            if (Boolean.getBoolean("coe619.busyPeakTie") && bestPeak <= busyPeak) comparePeaks = false;
            boolean betterScore = score < bestScore || (score == bestScore
                && ((comparePeaks && peak < bestPeak - 1e-9)
                    || ((!comparePeaks || Math.abs(peak - bestPeak) <= 1e-9) && cost < bestCost)));
            boolean compareMoves = fewest && candidate.size() != best.size();
            boolean betterTie = compareMoves ? candidate.size() < best.size() : betterScore;
            if (count > bestCount || (count == bestCount && betterTie)) {
                if (count == bestCount && compareMoves) fewerMoves++;
                if (tieOnly && count == bestCount && !compareMoves) forecastTies++;
                bestCount = count;
                if (score == bestScore) tieChanges++;
                bestCost = cost;
                bestPeak = peak;
                bestScore = score;
                best = candidate;
            }
        }
        System.out.printf(java.util.Locale.ROOT,
            "POWERED_PLAN_CHOICE time=%s candidates=%d baseline=%d selected=%d%n",
            policy.getDatacenter().getSimulation().clock(),evaluated,baseline,bestScore);
        if (tieOnly) System.out.printf("FORECAST_TIE sources=%d updates=%d original=%d selected=%d%n",
            bestCount, forecastTies, unrestrictedScore, bestScore);
        if (fewest) System.out.printf("FEWER_MOVES updates=%d%n", fewerMoves);
        if (lowCost) System.out.printf("TRANSFER_TIE updates=%d%n", tieChanges);
        if (payback && !paysBack(existing, best, bestScore, policy.getDatacenter().getSimulation().clock()))
            return found;
        // A full four-VM evacuation is expensive to undo. Current admission
        // already holds 5% spare. Require a net shutdown in the next forecast.
        if (Boolean.getBoolean("coe619.checkReserve") && !existing.equals(best)) {
            Map<Host, Integer> departures = new IdentityHashMap<>();
            for (Vm vm : best.keySet()) {
                if (!existing.containsKey(vm)) departures.merge(vm.getHost(), 1, Integer::sum);
            }
            boolean fourVmBatch = (departures.containsValue(4) || (Boolean.getBoolean("coe619.forecastFifth") && departures.containsValue(5)));
            boolean skip = fourVmBatch && (bestScore >= 0
                || (Boolean.getBoolean("coe619.twoIntervals") && !hasTwoIntervalsOfDowntime())
                || (Boolean.getBoolean("coe619.fourthPayback")
                    && !paysBack(existing, best, bestScore, policy.getDatacenter().getSimulation().clock())));
            System.out.printf("RESERVE_CHECK largest=%d score=%d skip=%s%n",
                Collections.max(departures.values()), bestScore, skip);
            if (skip) return found;
            if (bestScore < 0 && policy instanceof ResearchRiskPolicy risk) risk.recordShutdownPlan(policy.getDatacenter().getSimulation().clock());
        }
        existing.putAll(best);
        return true;
    }

    // Optional moves are staged only for complete source evacuations.
    private static long emptiedSources(Map<Vm, Host> existing, Map<Vm, Host> plan) {
        return plan.keySet().stream().filter(vm -> !existing.containsKey(vm)).map(Vm::getHost).distinct().count();
    }

    // With identical link speeds, RAM predicts copy duration. Busy VMs lose
    // more CPU work per second during copying. Exclude already required moves.
    private static double transferCost(Map<Vm, Host> existing, Map<Vm, Host> plan) {
        double cost = 0;
        for (Vm vm : plan.keySet()) {
            if (!existing.containsKey(vm)) cost += demand(vm) * vm.getRam().getCapacity();
        }
        return cost;
    }

    private static double projectedDestinationPeak(Map<Vm, Host> plan) {
        Map<Host, List<Vm>> placements = new LinkedHashMap<>();
        plan.forEach((vm, target) -> placements.computeIfAbsent(target, host -> new ArrayList<>(
            host.getVmList().stream().filter(resident -> !plan.containsKey(resident)).toList())).add(vm));
        return placements.entrySet().stream().mapToDouble(entry ->
            destinationPeak(entry.getKey(), entry.getValue()))
            .max().orElse(0);
    }

    private static double destinationPeak(Host host, List<Vm> members) {
        double peak = groupRiskForecast(host, members);
        if (Boolean.getBoolean("coe619.recentPeakTie")) {
            double now = host.getSimulation().clock();
            for (int step = 0; step <= 4 && now >= step * 300; step++) {
                double time = now - step * 300;
                double observed = members.stream().mapToDouble(vm -> ConsolidationExperiment.rawVmDemand(vm, time)).sum();
                peak = Math.max(peak, observed);
            }
        }
        return peak / host.getTotalMipsCapacity();
    }

    // One five-minute interval, ignoring transfer time. Charge one server interval
    // for each extra host-equivalent of overload newly created at a destination.
    private static int projectedServerSeconds(Map<Vm, Host> existing, Map<Vm, Host> plan) {
        Set<Host> sources = new HashSet<>();
        Map<Host, List<Vm>> arrivals = new HashMap<>();
        for (var move : plan.entrySet()) {
            if (existing.containsKey(move.getKey())) continue;
            sources.add(move.getKey().getHost());
            arrivals.computeIfAbsent(move.getValue(),host->new ArrayList<>()).add(move.getKey());
        }
        int net = -sources.size();
        for (var entry : arrivals.entrySet()) {
            Host host = entry.getKey();
            List<Vm> residents = new ArrayList<>(host.getVmList());
            existing.forEach((vm,target)->{if(target==host)residents.add(vm);});
            double capacity = host.getTotalMipsCapacity();
            double before = groupRiskForecast(host,residents);
            residents.addAll(entry.getValue());
            double after = groupRiskForecast(host,residents);
            net += (int)(Math.ceil(Math.max(0,after/capacity-1-1e-12))
                - Math.ceil(Math.max(0,before/capacity-1-1e-12)));
        }
        return 300*net;
    }

    private static boolean planInternal(VmAllocationPolicyMigrationAbstract policy, Set<Host> overloaded,
                               Map<Vm, Host> existing, Host first, boolean logPlans) {
        List<Host> hosts = new ArrayList<>(policy.getDatacenter().getHostList());
        hosts.sort(Comparator.comparingLong(Host::getId));
        // Use a smaller batch when total current demand fits on two typical hosts.
        boolean smallBatch = (Boolean.getBoolean("coe619.adaptiveBatch")
            || (Boolean.getBoolean("coe619.firstShutdown") && policy instanceof ResearchRiskPolicy risk && risk.hasShutdownPlan()))
            && !hosts.isEmpty()
            && hosts.stream().flatMap(h -> h.getVmList().stream()).distinct()
                .mapToDouble(UnderloadReservationPlanner::demand).sum()
                <= 2 * (Boolean.getBoolean("coe619.batchBuffer") ? 0.95 : 1.0) * hosts.stream().mapToDouble(Host::getTotalMipsCapacity).average().orElse(0);
        Map<Host, Room> rooms = new IdentityHashMap<>();
        for (Host host : hosts) rooms.put(host, new Room(host));
        Set<Host> ignoredSources = Collections.newSetFromMap(new IdentityHashMap<>());
        Set<Host> ignoredTargets = Collections.newSetFromMap(new IdentityHashMap<>());
        for (Host host : hosts) {
            if (!host.isActive() || host.isFailed() || transferring(host) || overloaded.contains(host)) {
                ignoredSources.add(host); ignoredTargets.add(host);
            }
        }
        for (Map.Entry<Vm, Host> entry : existing.entrySet()) {
            ignoredSources.add(entry.getValue());
            Room room=rooms.get(entry.getValue());
            if (room == null) throw new IllegalArgumentException("Cross-datacenter planning is unsupported");
            if (!entry.getValue().getVmList().contains(entry.getKey())) room.reserve(entry.getKey());
        }
        Map<Vm, Host> staged = new LinkedHashMap<>();
        boolean found = false;
        while (true) {
            Host source = hosts.stream()
                .filter(h -> !ignoredSources.contains(h) && !h.getVmList().isEmpty())
                .filter(h -> eligibleSource(policy,h,rooms.get(h)))
                .min(Comparator.comparingInt((Host h)->h==first?0:1)
                    .thenComparingDouble(Host::getCpuPercentUtilization).thenComparingLong(Host::getId))
                .orElse(Host.NULL);
            if (source == Host.NULL) break;
            found = true; ignoredSources.add(source); ignoredTargets.add(source);
            List<Vm> candidates = new ArrayList<>(source.getMigratableVms());
            if (candidates.size() != source.getVmList().size()) continue;
            // Restrict optional evacuations only. Overload relief is already staged.
            if (policy instanceof ResearchRiskPolicy
                && candidates.size() > (Boolean.getBoolean("coe619.forecastFifth") ? 5 : (smallBatch && !Boolean.getBoolean("coe619.safeFourth") ? 3 : Integer.getInteger("coe619.maxEvacuationVms", Integer.MAX_VALUE)))) continue;
            if (policy instanceof ResearchRiskPolicy && Boolean.getBoolean("coe619.transferBudget")) {
                // Equal link speeds and simultaneous copies. Budget half a host's
                // demand for one 2 GiB transfer at the scheduler's 10% penalty.
                double linkMbps = source.getBw().getCapacity() * 0.5;
                double lostMi = 0;
                for (Vm vm : candidates) {
                    double seconds = 8.0 * vm.getRam().getCapacity() / linkMbps;
                    lostMi += 0.10 * demand(vm) * seconds;
                }
                double budgetMi = 0.10 * 0.5 * source.getTotalMipsCapacity() * 8.0 * 2048 / linkMbps;
                if (lostMi > budgetMi) continue;
            }
            boolean orderByRisk = Boolean.getBoolean("coe619.orderFourthByRisk")
                && policy instanceof ResearchRiskPolicy && candidates.size() == 4;
            candidates.sort(Comparator.comparingDouble((Vm vm) -> orderByRisk
                ? Math.max(demand(vm), riskForecast(vm, source))
                : vm.getTotalCpuMipsUtilization(source.getSimulation().clock()))
                .reversed().thenComparingLong(Vm::getId));
            Map<Host, Room> trial = new IdentityHashMap<>();
            for (Host host : hosts) trial.put(host, new Room(rooms.get(host)));
            Map<Vm, Host> proposal = new LinkedHashMap<>();
            boolean searchAlternates = Boolean.getBoolean("coe619.searchFourthDestinations")
                && policy instanceof ResearchRiskPolicy && candidates.size() == 4;
            List<Set<Host>> rejected = new ArrayList<>();
            List<Room> savedRooms = new ArrayList<>();
            if (searchAlternates) {
                for (int i = 0; i < candidates.size(); i++) rejected.add(new HashSet<>());
            }
            boolean fits = true;
            int index = 0;
            while (index < candidates.size()) {
                Vm vm = candidates.get(index);
                Host best = Host.NULL;
                double bestCost = Double.POSITIVE_INFINITY;
                boolean preferReuse = policy instanceof ResearchRiskPolicy && Boolean.getBoolean("coe619.preferEvacuationReuse");
                boolean bestReusesDestination = false;
                for (Host target : hosts) {
                    if (searchAlternates && rejected.get(index).contains(target)) continue;
                    Room room = trial.get(target);
                    if (policy instanceof ResearchRiskPolicy && Boolean.getBoolean("coe619.fourthActiveOnly") && candidates.size() == 4
                        && (!target.isActive() || target.getVmList().isEmpty())) continue;
                    if (ignoredTargets.contains(target) || target == vm.getHost() || !target.isSuitableForVm(vm)) continue;
                    double capacity = target.getTotalMipsCapacity();
                    if (!Boolean.getBoolean("coe619.globalPacking") && room.reservedCpu / capacity < policy.getUnderUtilizationThreshold()) continue;
                    double cpu = vm.getTotalCpuMipsRequested();
                    if (room.reservedCpu + cpu > capacity*(Boolean.getBoolean("coe619.fluidCpu")?2:1) + 1e-9 || room.ram < vm.getRam().getCapacity()
                        || room.bw < vm.getBw().getCapacity() || room.storage < vm.getStorage().getCapacity()) continue;
                    double admittedCpu = Boolean.getBoolean("coe619.underloadDemandAdmission")
                        ? room.demandCpu + demand(vm) : room.reservedCpu + cpu;
                    if(Boolean.getBoolean("coe619.vmGroupAdmission") && policy instanceof PredictiveLinearRegressionPolicy) {
                        double now=target.getSimulation().clock();
                        double predicted=0;
                        for(Vm member:room.members) predicted+=learners.computeIfAbsent(member,ignored->new VmForecast()).forecast(member,now);
                        predicted+=learners.computeIfAbsent(vm,ignored->new VmForecast()).forecast(vm,now);
                        double prospective=Math.max(admittedCpu,predicted);
                        System.out.printf(java.util.Locale.ROOT,"VM_GROUP_ADMISSION time=%s host=%d vm=%d members=%d current=%s forecast=%s veto=%s%n",
                            now,target.getId(),vm.getId(),room.members.size()+1,admittedCpu/capacity,predicted/capacity,
                            admittedCpu/capacity<=ConsolidationExperiment.resolvedUpperThreshold(policy,target) && prospective/capacity>ConsolidationExperiment.resolvedUpperThreshold(policy,target));
                        admittedCpu=prospective;
                    }
                    if (Boolean.getBoolean("coe619.predictiveUnderloadAdmission")
                        && policy instanceof PredictiveLinearRegressionPolicy predictive) {
                        double forecast = predictive.currentPlanningForecast(target);
                        System.out.printf(java.util.Locale.ROOT,"ADMISSION_FORECAST_CHECK time=%s host=%d vm=%d available=%s current=%s forecast=%s%n",
                            target.getSimulation().clock(),target.getId(),vm.getId(),Double.isFinite(forecast),admittedCpu/capacity,forecast);
                        if (Double.isFinite(forecast)) {
                            // The incoming VMs retain their current demand in both controls.
                            // Only the existing target group's already-issued forecast differs.
                            double originalDemand = target.getVmList().stream().mapToDouble(UnderloadReservationPlanner::demand).sum();
                            double projected = Math.max(room.demandCpu, forecast * capacity + room.demandCpu - originalDemand) + demand(vm);
                            if (admittedCpu / capacity <= ConsolidationExperiment.resolvedUpperThreshold(policy,target)
                                && projected / capacity > ConsolidationExperiment.resolvedUpperThreshold(policy,target)) {
                                System.out.printf(java.util.Locale.ROOT,"ADMISSION_FORECAST_VETO time=%s host=%d vm=%d current=%s projected=%s forecast=%s%n",
                                    target.getSimulation().clock(),target.getId(),vm.getId(),admittedCpu/capacity,projected/capacity,forecast);
                            }
                            admittedCpu = projected;
                        }
                    }
                    double cpuLimit = ConsolidationExperiment.resolvedUpperThreshold(policy,target);
                    if (policy instanceof ResearchRiskPolicy && candidates.size() == 5
                        && Boolean.getBoolean("coe619.fifthHeadroom")) cpuLimit = Math.min(cpuLimit, 0.90);
                    if (admittedCpu / capacity > cpuLimit) continue;
                    if(!futureFits(policy,target,room.members,vm,true))continue;
                    double powerFraction=(room.allocatedCpu+(Boolean.getBoolean("coe619.fluidCpu")?demand(vm):cpu))/capacity;
                    if(powerFraction>1+1e-9)throw new IllegalStateException("Prospective power exceeds physical CPU: "+powerFraction
                        +" time="+target.getSimulation().clock()+" host="+target.getId()+" allocated="+room.allocatedCpu+" demand="+room.demandCpu+" candidate="+demand(vm)
                        +" members="+room.members.stream().map(v->v.getId()+":"+demand(v)+":"+v.getTotalCpuMipsUtilization()).toList());
                    double cost = target.getPowerModel().getPower(Math.min(1,powerFraction))
                        - target.getPowerModel().getPower();
                    // Research best-fit ablation: choose the fullest safe prospective group.
                    // Current and forecast ranking share every admission/resource rule.
                    String ranking=System.getProperty("coe619.destinationRanking","power");
                    if(policy instanceof ResearchRiskPolicy risk && !ranking.equals("power")) {
                        Set<Vm> group=Collections.newSetFromMap(new IdentityHashMap<>());
                        group.addAll(room.members);group.add(vm);
                        int thirdHistory = Integer.getInteger("coe619.fullThirdHistorySteps", 0);
                        if (thirdHistory > 0 && candidates.size() == 3
                            && room.ram == vm.getRam().getCapacity()
                            && !recentDemandFits(target, group, thirdHistory)) continue;
                        if (Boolean.getBoolean("coe619.fullFifthHistory") && candidates.size() == 5
                            && room.ram == vm.getRam().getCapacity()
                            && !recentDemandFits(target, group, Integer.getInteger("coe619.fullFifthHistorySteps", 5))) continue;
                        if (candidates.size() == 5 && Boolean.getBoolean("coe619.recentDemandGuard")
                            && !recentDemandFits(target, group, 3)) continue;
                        int historySteps = Integer.getInteger("coe619.hourDemandSteps", 12);
                        if (Boolean.getBoolean("coe619.fullRamHistory") && candidates.size() == 4
                                && room.ram == vm.getRam().getCapacity()) {
                            // A full receiver cannot accept another VM to relieve a later spike elsewhere.
                            historySteps = Integer.getInteger("coe619.fullFourthHistorySteps", 5);
                            if (Boolean.getBoolean("coe619.lowDemandFourthHistory")
                                && admittedCpu <= 0.85 * capacity
                                && groupRiskForecast(target, group) <= 0.85 * capacity) {
                                historySteps = Math.min(historySteps, 2);
                            }
                        } else if (Boolean.getBoolean("coe619.fullRamHistory") && candidates.size() == 4) {
                            historySteps = Integer.getInteger("coe619.openHistorySteps", historySteps);
                        }
                        if (Boolean.getBoolean("coe619.hourDemandGuard")
                            && candidates.size() >= (Boolean.getBoolean("coe619.hourDemandFifthOnly") ? 5 : 4)
                            && (!Boolean.getBoolean("coe619.hourDemandFourthOnly") || candidates.size() == 4)
                            && !recentDemandFits(target, group, risk.consolidationHistorySteps(
                                historySteps, candidates.size(),
                                target.getSimulation().clock()),
                                Boolean.getBoolean("coe619.allowOneFullFourthOutlier") && candidates.size() == 4
                                    && room.ram == vm.getRam().getCapacity())) continue;
                        double load=ranking.equals("forecast")?groupRiskForecast(target,group)
                            :group.stream().mapToDouble(UnderloadReservationPlanner::demand).sum();
                        cost=-load/capacity;
                        if (smallBatch || Boolean.getBoolean("coe619.spreadForecast")) {
                            cost = groupRiskForecast(target, group) / capacity;
                            // Large optional transfers must also fit the forecast admission limit.
                            if (((Boolean.getBoolean("coe619.guardLargeBatch") || (smallBatch && Boolean.getBoolean("coe619.safeFourth"))) && candidates.size() == 4
                                || (Boolean.getBoolean("coe619.forecastFifth") && candidates.size() == 5))
                                && cost > (Boolean.getBoolean("coe619.physicalFourthForecast") ? 1.0
                                    : cpuLimit)) continue;
                        }
                        if (ranking.equals("forecast_uptime")) {
                            double projected = groupRiskForecast(target,group)/capacity;
                            // Prefer room for the next reading so the move is less likely to need undoing.
                            // The current-load score is in [-1,0]; any projected overload ranks after safe options.
                            if (projected > 1) cost = 1 + projected;
                        }
                    }
                    boolean reusesDestination = preferReuse && proposal.containsValue(target);
                    if ((reusesDestination && !bestReusesDestination)
                        || (reusesDestination == bestReusesDestination && cost < bestCost)) {
                        bestCost = cost;
                        best = target;
                        bestReusesDestination = reusesDestination;
                    }
                }
                if (best == Host.NULL) {
                    if (!searchAlternates || index == 0) { fits = false; break; }
                    rejected.get(index).clear();
                    index--;
                    Host previous = proposal.remove(candidates.get(index));
                    trial.put(previous, savedRooms.remove(index));
                    rejected.get(index).add(previous);
                    continue;
                }
                if (searchAlternates) savedRooms.add(new Room(trial.get(best)));
                proposal.put(vm, best); trial.get(best).reserve(vm);
                index++;
            }
            if (fits && !proposal.isEmpty()) {
                if(logPlans && policy instanceof ResearchRiskPolicy && Boolean.getBoolean("coe619.forecastEvacuationOnly"))
                    System.out.printf(java.util.Locale.ROOT,"EVACUATION_PLAN source=%d vms=%d destinations=%d%n",
                        source.getId(),proposal.size(),proposal.values().stream().distinct().count());
                rooms.clear(); rooms.putAll(trial); staged.putAll(proposal); ignoredSources.addAll(proposal.values());
            }
        }
        existing.putAll(staged);
        return found;
    }
}
