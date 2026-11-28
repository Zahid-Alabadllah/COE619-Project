import java.nio.file.*;
import java.util.jar.*;
import org.objectweb.asm.*;
/** Narrow runtime compatibility repair for CloudSim Plus 8.0.0; never modifies its jar. */
public class MutableMigrationMapPatch {
 public static void main(String[] args) throws Exception {
  final String entry="org/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract.class";
  byte[] original;
  try(JarFile jar=new JarFile(args[0])) { original=jar.getInputStream(jar.getJarEntry(entry)).readAllBytes(); }
  ClassWriter writer=new ClassWriter(ClassWriter.COMPUTE_MAXS);
  int[] changes={0};
  final boolean stable=args.length>2 && Boolean.parseBoolean(args[2]);
  final boolean readOnly=args.length>3 && Boolean.parseBoolean(args[3]);
  final boolean fluid=args.length>4 && Boolean.parseBoolean(args[4]);
  int[] demandSites={0};
  int[] powerSites={0};
  int[] detectionSites={0};
  int[] transferRestoreSites={0};
  int[] readOnlySites={0};
  int[] orderedMaps={0};
  int[] orderedHosts={0};
  new ClassReader(original).accept(new ClassVisitor(Opcodes.ASM9,writer) {
   @Override public MethodVisitor visitMethod(int access,String name,String desc,String sig,String[] exceptions) {
    MethodVisitor next=super.visitMethod(access,name,desc,sig,exceptions);
    if(readOnly && name.equals("updateMigrationMapFromUnderloadedHosts")) {
     readOnlySites[0]++;
     next.visitCode();
     next.visitVarInsn(Opcodes.ALOAD,0);
     next.visitVarInsn(Opcodes.ALOAD,0);next.visitVarInsn(Opcodes.ALOAD,1);next.visitVarInsn(Opcodes.ALOAD,2);
     next.visitMethodInsn(Opcodes.INVOKESTATIC,"kfupm/coe619/UnderloadReservationPlanner","plan",
      "(Lorg/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract;Ljava/util/Set;Ljava/util/Map;)Z",false);
     next.visitFieldInsn(Opcodes.PUTFIELD,"org/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract","underloaded","Z");
     next.visitInsn(Opcodes.RETURN);next.visitMaxs(0,0);next.visitEnd();return null;
    }
    return new MethodVisitor(Opcodes.ASM9,next) {
     int temporaryLocal=-1;
     @Override public void visitInsn(int opcode) {
      if(fluid && name.equals("restoreAllocation") && opcode==Opcodes.RETURN) {
       super.visitVarInsn(Opcodes.ALOAD,0);
       super.visitMethodInsn(Opcodes.INVOKESTATIC,"kfupm/coe619/FluidVmScheduler","restoreTransferFlags","(Lorg/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract;)V",false);
       transferRestoreSites[0]++;
      }
      if(fluid && name.equals("getOptimizedAllocationMap") && opcode==Opcodes.ARETURN) {
       super.visitInsn(Opcodes.DUP);
       super.visitVarInsn(Opcodes.ALOAD,0);
       super.visitMethodInsn(Opcodes.INVOKESTATIC,"kfupm/coe619/FluidVmScheduler","refreshAfterPlanning","(Ljava/util/Map;Lorg/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract;)V",false);
      }
      super.visitInsn(opcode);
     }
     @Override public void visitVarInsn(int opcode,int variable) {
      if(fluid && name.equals("isNotHostOverloadedAfterAllocation") && opcode==Opcodes.ASTORE && temporaryLocal<0)temporaryLocal=variable;
      super.visitVarInsn(opcode,variable);
     }
     @Override public void visitCode() {
      super.visitCode();
      if(stable && name.equals("getMigrationMapFromOverloadedHosts")) {
       // Host.compareTo sorts by ID. Do not let simulation identity hashes
       // determine which overloaded source is planned first.
       super.visitTypeInsn(Opcodes.NEW,"java/util/TreeSet");
       super.visitInsn(Opcodes.DUP);
       super.visitVarInsn(Opcodes.ALOAD,1);
       super.visitMethodInsn(Opcodes.INVOKESPECIAL,"java/util/TreeSet","<init>","(Ljava/util/Collection;)V",false);
       super.visitVarInsn(Opcodes.ASTORE,1);
       orderedHosts[0]++;
      }
     }
     @Override public void visitTypeInsn(int opcode,String type) {
      if(stable && opcode==Opcodes.NEW && type.equals("java/util/HashMap")) {
       orderedMaps[0]++;
       super.visitTypeInsn(opcode,"java/util/LinkedHashMap");
      } else super.visitTypeInsn(opcode,type);
     }
     @Override public void visitMethodInsn(int opcode,String owner,String method,String descriptor,boolean itf) {
      if(fluid && name.equals("isOverloaded") && method.equals("getCpuPercentUtilization") && descriptor.equals("()D")) {
       super.visitMethodInsn(Opcodes.INVOKESTATIC,"kfupm/coe619/ConsolidationExperiment","rawExecutingCpuFraction","(Lorg/cloudsimplus/hosts/Host;)D",false);detectionSites[0]++;
      } else if(fluid && name.equals("isNotHostOverloadedAfterAllocation") && method.equals("getHostCpuPercentRequested") && descriptor.equals("(Lorg/cloudsimplus/hosts/Host;)D")) {
       if(temporaryLocal!=3)throw new IllegalStateException("Unexpected temporary VM local");
       super.visitVarInsn(Opcodes.ALOAD,2);super.visitVarInsn(Opcodes.ALOAD,3);
       super.visitMethodInsn(Opcodes.INVOKESTATIC,"kfupm/coe619/UnderloadReservationPlanner","prospectiveRawCpu","(Lorg/cloudsimplus/allocationpolicies/migration/VmAllocationPolicyMigrationAbstract;Lorg/cloudsimplus/hosts/Host;Lorg/cloudsimplus/vms/Vm;Lorg/cloudsimplus/vms/Vm;)D",false);
       demandSites[0]++;
      } else if(fluid && name.equals("getPowerAfterAllocation") && method.equals("getMaxUtilizationAfterAllocation") && descriptor.equals("(Lorg/cloudsimplus/hosts/Host;Lorg/cloudsimplus/vms/Vm;)D")) {
       // Existing stack: this,host,candidate. Remove only the receiver below both arguments.
       super.visitInsn(Opcodes.DUP2_X1);super.visitInsn(Opcodes.POP2);super.visitInsn(Opcodes.POP);
       super.visitMethodInsn(Opcodes.INVOKESTATIC,"kfupm/coe619/ConsolidationExperiment","rawPowerAfterAllocation",descriptor,false);powerSites[0]++;
      } else if(name.equals("getMigrationMapFromOverloadedHosts") && opcode==Opcodes.INVOKESTATIC && owner.equals("java/util/Collections") && method.equals("emptyMap") && descriptor.equals("()Ljava/util/Map;")) {
       final String map=stable?"java/util/LinkedHashMap":"java/util/HashMap";
       super.visitTypeInsn(Opcodes.NEW,map);
       super.visitInsn(Opcodes.DUP);
       super.visitMethodInsn(Opcodes.INVOKESPECIAL,map,"<init>","()V",false);
       changes[0]++;
      } else if(stable && opcode==Opcodes.INVOKESPECIAL && owner.equals("java/util/HashMap") && method.equals("<init>")) {
       super.visitMethodInsn(opcode,"java/util/LinkedHashMap",method,descriptor,itf);
      } else super.visitMethodInsn(opcode,owner,method,descriptor,itf);
     }
    };
   }
  },0);
  if(changes[0]!=1) throw new IllegalStateException("Expected exactly one known defective return path, found "+changes[0]);
  if(stable && (orderedMaps[0]!=4 || orderedHosts[0]!=1)) throw new IllegalStateException("Unexpected planning sites: maps="+orderedMaps[0]+" hosts="+orderedHosts[0]);
  if(readOnly && readOnlySites[0]!=1) throw new IllegalStateException("Unexpected underload planning site count: "+readOnlySites[0]);
  if(fluid && demandSites[0]!=1)throw new IllegalStateException("Unexpected demand admission sites: "+demandSites[0]);
  if(fluid && powerSites[0]!=1)throw new IllegalStateException("Unexpected fluid power sites: "+powerSites[0]);
  if(fluid && detectionSites[0]!=1)throw new IllegalStateException("Unexpected raw-demand detection sites: "+detectionSites[0]);
  if(fluid && transferRestoreSites[0]!=1)throw new IllegalStateException("Unexpected migration restoration sites: "+transferRestoreSites[0]);
  Path output=Path.of(args[1]).resolve(entry);
  Files.createDirectories(output.getParent());Files.write(output,writer.toByteArray());
  System.out.println("Applied one mutable-map repair to generated runtime classes; original dependency jar unchanged.");
  if(readOnly) System.out.println("Research-only: underload planning uses numeric reservations, with real host state untouched.");
  if(stable) System.out.println("Opt-in stable planning: four insertion-ordered maps and ID-sorted overloaded sources.");
 }
}
