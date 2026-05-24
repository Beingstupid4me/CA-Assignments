import os
import m5
from m5.objects import *
from caches import *  

def validate_files():
    thispath = os.path.dirname(os.path.realpath(__file__))
    default_binary = os.path.join(thispath, "../../../tests/test-progs/hello/bin/riscv/linux/qsort_small")

    # Input file path
    input_file = os.path.join(thispath, "input.txt")

    # Binary to execute
    SimpleOpts.add_option("binary", nargs="?", default=default_binary)

    # Finalize the arguments and grab the args so we can pass them to our objects
    args = SimpleOpts.parse_args()

    # Check if binary exists
    if not os.path.isfile(args.binary):
        print(f"Error: Binary not found at {args.binary}")
        m5.exit(1)

    # Check if input file exists
    if not os.path.isfile(input_file):
        print(f"Error: Input file not found at {input_file}")
        m5.exit(1)

    return args.binary, input_file

def create_system():
    return System()

def create_clk_domain():
    return SrcClockDomain()

def create_voltage_domain():
    return VoltageDomain()

def set_clock_properties(clk_domain):
    clk_domain.clock = "1GHz"

def set_memory_mode(system):
    system.mem_mode = "timing"

def set_memory_ranges(system):
    system.mem_ranges = [AddrRange("8192MB")]

def create_cpu():
    return RiscvTimingSimpleCPU()

def create_basic_system():
    riscv_timing_simple_cpu = create_system()
    riscv_timing_simple_cpu.clk_domain = create_clk_domain()
    riscv_timing_simple_cpu.clk_domain.voltage_domain = create_voltage_domain()
    set_clock_properties(riscv_timing_simple_cpu.clk_domain)
    set_memory_mode(riscv_timing_simple_cpu)
    set_memory_ranges(riscv_timing_simple_cpu)
    riscv_timing_simple_cpu.cpu = create_cpu()
    return riscv_timing_simple_cpu

def setup_l1_caches(riscv_timing_simple_cpu):
    riscv_timing_simple_cpu.cpu.dcache = L1DCache()
    riscv_timing_simple_cpu.cpu.dcache.connectCPU(riscv_timing_simple_cpu.cpu)
    riscv_timing_simple_cpu.cpu.icache = L1ICache()
    riscv_timing_simple_cpu.cpu.icache.connectCPU(riscv_timing_simple_cpu.cpu)

def setup_l2_bus_and_cache(riscv_timing_simple_cpu):
    riscv_timing_simple_cpu.l2bus = L2XBar()
    riscv_timing_simple_cpu.cpu.icache.connectBus(riscv_timing_simple_cpu.l2bus)
    riscv_timing_simple_cpu.cpu.dcache.connectBus(riscv_timing_simple_cpu.l2bus)
    riscv_timing_simple_cpu.l2cache = L2Cache()

def connect_l2_to_mem(riscv_timing_simple_cpu):
    riscv_timing_simple_cpu.l2cache.connectCPUSideBus(riscv_timing_simple_cpu.l2bus)
    riscv_timing_simple_cpu.membus = SystemXBar()
    riscv_timing_simple_cpu.l2cache.connectMemSideBus(riscv_timing_simple_cpu.membus)

def setup_interrupts_and_ports(riscv_timing_simple_cpu):
    riscv_timing_simple_cpu.cpu.createInterruptController()
    riscv_timing_simple_cpu.system_port = riscv_timing_simple_cpu.membus.cpu_side_ports

def setup_memory_controller(riscv_timing_simple_cpu):
    riscv_timing_simple_cpu.mem_ctrl = MemCtrl()
    riscv_timing_simple_cpu.mem_ctrl.dram = DDR3_1600_8x8()
    riscv_timing_simple_cpu.mem_ctrl.dram.range = riscv_timing_simple_cpu.mem_ranges[0]
    riscv_timing_simple_cpu.mem_ctrl.port = riscv_timing_simple_cpu.membus.mem_side_ports

def setup_workload_and_process(riscv_timing_simple_cpu, binary, input_file):
    riscv_timing_simple_cpu.workload = SEWorkload.init_compatible(binary)
    process = Process()
    process.cmd = [binary, input_file]
    riscv_timing_simple_cpu.cpu.workload = process
    riscv_timing_simple_cpu.cpu.createThreads()

def initialize_simulation(my_system):
    root = Root(full_system=False, system=my_system)
    m5.instantiate()
    exit_event = m5.simulate()
    print(f"Exiting @ tick {m5.curTick()} because {exit_event.getCause()}")

# Validate files and get paths
binary, input_file = validate_files()

# Create the basic system
riscv_timing_simple_cpu = create_basic_system()

# Set up caches, buses, and controllers
setup_l1_caches(riscv_timing_simple_cpu)
setup_l2_bus_and_cache(riscv_timing_simple_cpu)
connect_l2_to_mem(riscv_timing_simple_cpu)
setup_interrupts_and_ports(riscv_timing_simple_cpu)
setup_memory_controller(riscv_timing_simple_cpu)
setup_workload_and_process(riscv_timing_simple_cpu, binary, input_file)

# Initialize the simulation with the created system
initialize_simulation(riscv_timing_simple_cpu)