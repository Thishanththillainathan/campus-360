"""Shared foundational and Embedded Systems Engineer competencies, tasks, and quizzes."""

EMBEDDED_AND_SHARED_SKILLS = [
    {
        "slug": "c-programming",
        "name": "C Programming Fundamentals",
        "category": "Programming",
        "description": "Pointers, memory layout, structs, bitwise operators, and header modularity.",
        "tasks": [
            {
                "title": "Master C pointers, structs, and memory segments",
                "task_type": "reading",
                "description": "Review stack vs heap allocation, pointer arithmetic, const-correctness, and struct padding.",
                "resource_url": "https://en.cppreference.com/w/c/language",
                "estimated_hours": 4,
            },
            {
                "title": "Implement a fixed-size ring buffer in C",
                "task_type": "practice",
                "description": "Write a header-only circular FIFO buffer with unit assertions and zero dynamic allocation.",
                "resource_url": "https://www.gnu.org/software/gnu-c-manual/gnu-c-manual.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "What does the `volatile` keyword tell a C compiler?",
                "options": [
                    "Store the variable in flash memory instead of RAM",
                    "Do not optimize away reads or writes because the value can change externally",
                    "Make the variable thread-safe across interrupts automatically",
                    "Allocate the variable on the heap",
                ],
                "correct_index": 1,
                "explanation": "`volatile` prevents the compiler from caching a variable in a register when hardware or an ISR may modify it.",
            },
            {
                "prompt": "Given `uint8_t x = 0x0A;`, what is the value of `x | (1U << 2)`?",
                "options": ["0x08", "0x0E", "0x02", "0x0F"],
                "correct_index": 1,
                "explanation": "0x0A is 1010 in binary; setting bit 2 (0100) produces 1110 = 0x0E.",
            },
            {
                "prompt": "Why are dynamic allocations (`malloc`/`free`) typically avoided in hard real-time firmware?",
                "options": [
                    "C compilers forbid malloc on 32-bit CPUs",
                    "Heap fragmentation and non-deterministic allocation latency",
                    "Stack memory is slower than heap memory",
                    "malloc cannot allocate structs",
                ],
                "correct_index": 1,
                "explanation": "Deterministic memory pools and static buffers prevent heap fragmentation and unbounded allocation time.",
            },
        ],
    },
    {
        "slug": "digital-electronics",
        "name": "Digital Electronics & Logic",
        "category": "Hardware",
        "description": "Boolean logic, combinational/sequential circuits, flip-flops, pull-ups, and timing.",
        "tasks": [
            {
                "title": "Review combinational gates, latches, and flip-flops",
                "task_type": "reading",
                "description": "Study setup/hold time, synchronous counters, and CMOS logic voltage levels.",
                "resource_url": "https://www.electronics-tutorials.ws/boolean/bool_1.html",
                "estimated_hours": 4,
            },
            {
                "title": "Design a debounced switch and open-drain pull-up circuit",
                "task_type": "practice",
                "description": "Calculate RC debounce time constant and I2C pull-up resistor sizing for 3.3V logic.",
                "resource_url": "https://www.allaboutcircuits.com/textbook/digital/",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "Why does an open-drain output require an external pull-up resistor?",
                "options": [
                    "It can only sink current to ground and cannot actively drive HIGH",
                    "It converts AC voltage into DC voltage",
                    "It prevents clock skew on SPI lines",
                    "It boosts current output above 5V",
                ],
                "correct_index": 0,
                "explanation": "Open-drain pins pull LOW via a MOSFET and rely on a pull-up resistor to reach logic HIGH.",
            },
            {
                "prompt": "What is metastability in a flip-flop?",
                "options": [
                    "A permanent short circuit in CMOS gates",
                    "An undefined output state caused by violating setup or hold timing",
                    "Excessive current draw during sleep mode",
                    "A floating-point rounding error",
                ],
                "correct_index": 1,
                "explanation": "When an asynchronous input transitions during the setup/hold window, the flip-flop output can linger at an intermediate voltage.",
            },
        ],
    },
    {
        "slug": "python-programming",
        "name": "Python Programming & Scripting",
        "category": "Programming",
        "description": "Clean Python 3 syntax, data structures, virtual environments, file I/O, and CLI tooling.",
        "tasks": [
            {
                "title": "Complete Python 3 standard library & data structures tutorial",
                "task_type": "reading",
                "description": "Practice lists, dicts, sets, pathlib, comprehensions, and exception handling.",
                "resource_url": "https://docs.python.org/3/tutorial/",
                "estimated_hours": 4,
            },
            {
                "title": "Build a CSV/log parser CLI tool in Python",
                "task_type": "practice",
                "description": "Write an argparse script that parses telemetry logs and outputs summary statistics.",
                "resource_url": "https://docs.python.org/3/library/argparse.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What is the time complexity of checking `key in my_dict` on average in Python?",
                "options": ["O(n)", "O(log n)", "O(1)", "O(n log n)"],
                "correct_index": 2,
                "explanation": "Python dictionaries are hash tables, giving O(1) average-case key lookup.",
            },
            {
                "prompt": "Why should you use `with open(path) as f:` for file operations?",
                "options": [
                    "It runs file I/O on a background thread",
                    "It guarantees the file handle is closed even if an exception occurs",
                    "It compresses the file automatically",
                    "It bypasses OS file permissions",
                ],
                "correct_index": 1,
                "explanation": "Context managers ensure deterministic resource cleanup via `__exit__`.",
            },
        ],
    },
    {
        "slug": "git-version-control",
        "name": "Git & Version Control",
        "category": "Tooling",
        "description": "Branching, clean commits, rebasing, resolving merge conflicts, and pull requests.",
        "tasks": [
            {
                "title": "Read Pro Git chapters 1-3 on branching and merging",
                "task_type": "reading",
                "description": "Understand snapshots, staging area, three-way merges, and rebasing safely.",
                "resource_url": "https://git-scm.com/book/en/v2",
                "estimated_hours": 3,
            },
            {
                "title": "Practice branching, conflict resolution, and interactive rebase",
                "task_type": "practice",
                "description": "Create two diverging branches in a local repo, resolve a conflict, and inspect git log.",
                "resource_url": "https://git-scm.com/docs",
                "estimated_hours": 2,
            },
        ],
        "questions": [
            {
                "prompt": "Which command updates your local branch list and remote-tracking refs without modifying your working tree?",
                "options": ["git pull", "git fetch", "git merge", "git reset --hard"],
                "correct_index": 1,
                "explanation": "`git fetch` downloads remote refs and objects without merging into your current branch.",
            },
            {
                "prompt": "Why should you avoid force-pushing a rebased shared `main` branch?",
                "options": [
                    "Git forbids force-pushing main locally",
                    "It rewrites commit hashes that teammates already pulled, causing history divergence",
                    "It deletes all untracked files on remote servers",
                    "It disables `.gitignore` rules",
                ],
                "correct_index": 1,
                "explanation": "Rewriting shared commit history forces collaborators to manually reconcile diverged histories.",
            },
        ],
    },
    {
        "slug": "linux-shell",
        "name": "Linux & Shell Scripting",
        "category": "Systems",
        "description": "POSIX shell navigation, permissions, systemd/processes, pipes, and Makefiles.",
        "tasks": [
            {
                "title": "Master Bash pipelines, permissions, and process inspection",
                "task_type": "reading",
                "description": "Practice chmod, ps, grep, redirection, and environment variables.",
                "resource_url": "https://www.gnu.org/software/bash/manual/bash.html",
                "estimated_hours": 3,
            },
            {
                "title": "Write a Makefile to compile and test a multi-file C project",
                "task_type": "practice",
                "description": "Define pattern rules, compiler warning flags (-Wall -Wextra), and clean targets.",
                "resource_url": "https://www.gnu.org/software/make/manual/make.html",
                "estimated_hours": 3,
            },
        ],
        "questions": [
            {
                "prompt": "What does `chmod 750 deploy.sh` grant?",
                "options": [
                    "Read/write/execute for owner, read/execute for group, none for others",
                    "Read/write for everyone",
                    "Execute-only for owner",
                    "Full permissions for others",
                ],
                "correct_index": 0,
                "explanation": "7 = rwx (4+2+1), 5 = r-x (4+1), 0 = ---.",
            },
            {
                "prompt": "What does `cmd1 | cmd2` do in a shell?",
                "options": [
                    "Runs cmd2 only if cmd1 fails",
                    "Connects stdout of cmd1 to stdin of cmd2",
                    "Appends cmd1 output to a file named cmd2",
                    "Runs both commands in separate VMs",
                ],
                "correct_index": 1,
                "explanation": "A pipe (`|`) streams the standard output of the left command into standard input of the right.",
            },
        ],
    },
    {
        "slug": "microcontroller-arch",
        "name": "Microcontroller Architecture (ARM Cortex-M)",
        "category": "Hardware",
        "description": "Memory maps, NVIC, clock trees, GPIO registers, and startup boot sequences.",
        "tasks": [
            {
                "title": "Study ARM Cortex-M programmer's model and memory map",
                "task_type": "reading",
                "description": "Learn vector tables, reset handler, SRAM/Flash regions, and bus interfaces.",
                "resource_url": "https://developer.arm.com/documentation",
                "estimated_hours": 5,
            },
            {
                "title": "Trace reset-to-main startup flow in a linker script",
                "task_type": "practice",
                "description": "Map `.data` copy from Flash to SRAM and `.bss` zero-initialization.",
                "resource_url": "https://sourceware.org/binutils/docs/ld/",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What is stored at the very first word (offset 0x00) of an ARM Cortex-M vector table?",
                "options": [
                    "The `main()` function address",
                    "The initial Main Stack Pointer (MSP) value",
                    "The UART baud rate register",
                    "The SysTick reload value",
                ],
                "correct_index": 1,
                "explanation": "Cortex-M loads the initial stack pointer from 0x00000000 and the Reset Handler PC from 0x00000004.",
            },
            {
                "prompt": "Which memory section holds uninitialized global and static variables that must be zeroed before `main()`?",
                "options": [".text", ".rodata", ".bss", ".heap"],
                "correct_index": 2,
                "explanation": "The `.bss` section is zero-initialized by the startup code prior to calling `main()`.",
            },
        ],
    },
    {
        "slug": "embedded-c",
        "name": "Embedded C & Register Programming",
        "category": "Firmware",
        "description": "Memory-mapped I/O, bit-masking registers, fixed-width types, and linker sections.",
        "tasks": [
            {
                "title": "Read CMSIS register access patterns and bit manipulation idioms",
                "task_type": "reading",
                "description": "Practice atomic set/clear masks, `stdint.h` types, and `volatile` MMIO pointers.",
                "resource_url": "https://arm-software.github.io/CMSIS_6/latest/Core/index.html",
                "estimated_hours": 4,
            },
            {
                "title": "Write a bare-metal GPIO driver without vendor HAL",
                "task_type": "mini_project",
                "description": "Configure clock enable, mode bits, and output data register directly via MMIO structs.",
                "resource_url": "https://en.cppreference.com/w/c/types/integer",
                "estimated_hours": 6,
            },
        ],
        "questions": [
            {
                "prompt": "Which C expression clears bit 5 of a 32-bit hardware register `REG` without altering other bits?",
                "options": [
                    "REG |= (1U << 5);",
                    "REG &= ~(1U << 5);",
                    "REG ^= (1U << 5);",
                    "REG = ~(1U << 5);",
                ],
                "correct_index": 1,
                "explanation": "ANDing with the bitwise complement of `(1U << 5)` clears only bit 5 while preserving all other bits.",
            },
            {
                "prompt": "Why should embedded register structs use `uint32_t` instead of `int`?",
                "options": [
                    "`int` cannot be stored in SRAM",
                    "Exact width (`32 bits`) and unsigned bitwise shift behavior are guaranteed across toolchains",
                    "`uint32_t` automatically disables compiler optimization",
                    "`int` is always 64-bit on microcontrollers",
                ],
                "correct_index": 1,
                "explanation": "Fixed-width unsigned types from `<stdint.h>` guarantee register layout and avoid signed shift UB.",
            },
        ],
    },
    {
        "slug": "pcb-schematics",
        "name": "Schematic Capture & Circuit Reading",
        "category": "Hardware",
        "description": "Reading MCU datasheets, decoupling capacitors, voltage regulators, and KiCad basics.",
        "tasks": [
            {
                "title": "Learn KiCad schematic capture and ERC checks",
                "task_type": "reading",
                "description": "Practice symbols, net labels, power flags, and datasheet pinout verification.",
                "resource_url": "https://docs.kicad.org/",
                "estimated_hours": 4,
            },
            {
                "title": "Draw a minimal MCU carrier schematic with SWD header",
                "task_type": "practice",
                "description": "Include 100nF decoupling caps, reset pull-up, crystal load caps, and 3.3V LDO.",
                "resource_url": "https://docs.kicad.org/8.0/en/getting_started_in_kicad/getting_started_in_kicad.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "Why are 100 nF ceramic decoupling capacitors placed right next to MCU VDD pins?",
                "options": [
                    "To step down 12V to 3.3V",
                    "To supply high-frequency transient switching currents and reduce supply rail noise",
                    "To store backup battery power for days",
                    "To replace crystal oscillators",
                ],
                "correct_index": 1,
                "explanation": "Local decoupling capacitors minimize loop inductance and stabilize power rails during fast digital switching.",
            },
            {
                "prompt": "What does an Electrical Rules Check (ERC) catch in a schematic?",
                "options": [
                    "Copper trace impedance mismatch on 6-layer boards",
                    "Unconnected pins, shorted power nets, and conflicting output drivers",
                    "Component vendor stock shortages",
                    "Firmware stack overflows",
                ],
                "correct_index": 1,
                "explanation": "ERC validates schematic connectivity rules before PCB layout begins.",
            },
        ],
    },
    {
        "slug": "timers-interrupts",
        "name": "Timers, Interrupts & DMA",
        "category": "Firmware",
        "description": "ISR latency, NVIC priority preemption, PWM generation, and non-blocking DMA transfers.",
        "tasks": [
            {
                "title": "Study NVIC interrupt priorities and tail-chaining",
                "task_type": "reading",
                "description": "Understand ISR re-entrancy, volatile flag handoff, and hardware timer prescalers.",
                "resource_url": "https://developer.arm.com/documentation/dui0552/a/cortex-m3-peripherals/nested-vectored-interrupt-controller",
                "estimated_hours": 4,
            },
            {
                "title": "Implement non-blocking ADC sampling using Timer + DMA",
                "task_type": "practice",
                "description": "Trigger ADC conversions on timer overflow and process half/full DMA transfer interrupts.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/timer.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "What is best practice inside an Interrupt Service Routine (ISR)?",
                "options": [
                    "Call `printf` and floating-point formatting directly",
                    "Keep execution minimal: clear flags, copy data or signal a task, and return quickly",
                    "Wait in a polling loop for UART TX completion",
                    "Disable all interrupts permanently",
                ],
                "correct_index": 1,
                "explanation": "Short ISRs prevent missed interrupts and priority inversion across real-time peripherals.",
            },
            {
                "prompt": "How does DMA improve embedded system efficiency?",
                "options": [
                    "It doubles the CPU clock frequency",
                    "It transfers data between peripherals and memory without CPU intervention per byte",
                    "It encrypts flash memory automatically",
                    "It eliminates the need for peripheral clocks",
                ],
                "correct_index": 1,
                "explanation": "DMA offloads bulk byte transfers so the CPU can sleep or run control algorithms.",
            },
        ],
    },
    {
        "slug": "uart-spi-i2c",
        "name": "UART, SPI & I2C Serial Protocols",
        "category": "Protocols",
        "description": "Baud framing, SPI CPOL/CPHA modes, I2C ACK/NACK arbitration, and sensor drivers.",
        "tasks": [
            {
                "title": "Compare UART, SPI, and I2C electrical & framing rules",
                "task_type": "reading",
                "description": "Master start/stop conditions, clock polarity/phase, and ring-buffered UART RX.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/i2c.html",
                "estimated_hours": 4,
            },
            {
                "title": "Build an I2C IMU sensor driver with timeout error handling",
                "task_type": "mini_project",
                "description": "Read WHO_AM_I and 6-axis registers cleanly with bus recovery on NACK/timeout.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/spi_master.html",
                "estimated_hours": 6,
            },
        ],
        "questions": [
            {
                "prompt": "Which serial bus requires 7-bit or 10-bit device addressing and open-drain SDA/SCL pull-ups?",
                "options": ["SPI", "UART", "I2C", "RS-485"],
                "correct_index": 2,
                "explanation": "I2C shares two open-drain lines (SDA, SCL) across devices selected by address.",
            },
            {
                "prompt": "What do SPI `CPOL` and `CPHA` configure?",
                "options": [
                    "UART baud rate and parity bit",
                    "Clock idle polarity and the clock edge on which data is sampled",
                    "I2C pull-up resistor strength",
                    "CAN bus bit-stuffing length",
                ],
                "correct_index": 1,
                "explanation": "CPOL sets clock idle state (0/1) and CPHA chooses first vs second edge sampling.",
            },
        ],
    },
    {
        "slug": "hardware-debugging",
        "name": "JTAG/SWD & Logic Analyzer Debugging",
        "category": "Tooling",
        "description": "OpenOCD/GDB breakpoints, fault register triage, and decoding bus waveforms.",
        "tasks": [
            {
                "title": "Debug Cortex-M HardFaults with GDB and OpenOCD",
                "task_type": "reading",
                "description": "Inspect CFSR/HFSR registers, stacked PC/LR, and watchpoints in GDB.",
                "resource_url": "https://sourceware.org/gdb/current/onlinedocs/gdb.html/",
                "estimated_hours": 4,
            },
            {
                "title": "Capture and decode an SPI or I2C transaction on a logic analyzer",
                "task_type": "practice",
                "description": "Verify clock frequency, CS framing, and ACK bits using sigrok/PulseView.",
                "resource_url": "https://sigrok.org/wiki/Main_Page",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "What advantage does hardware SWD/JTAG debugging have over `printf` debugging on timing-sensitive buses?",
                "options": [
                    "It works without halting or injecting millisecond UART print delays before inspection",
                    "It automatically fixes race conditions",
                    "It requires no pins on the MCU",
                    "It increases flash endurance",
                ],
                "correct_index": 0,
                "explanation": "SWD/JTAG lets you inspect memory, fault registers, and hardware watchpoints without altering timing via UART prints.",
            },
            {
                "prompt": "When a Cortex-M processor enters HardFault, which stacked register points to the instruction that triggered or followed the fault?",
                "options": ["R0", "PC (Program Counter)", "PRIMASK", "SP"],
                "correct_index": 1,
                "explanation": "The exception stack frame saves R0-R3, R12, LR, PC, and xPSR so you can pinpoint the faulting instruction.",
            },
        ],
    },
    {
        "slug": "rtos-fundamentals",
        "name": "RTOS Tasks, Mutexes & Queues (FreeRTOS)",
        "category": "Firmware",
        "description": "Preemptive scheduling, priority inversion, mutexes vs semaphores, and message queues.",
        "tasks": [
            {
                "title": "Study FreeRTOS kernel scheduling, queues, and mutexes",
                "task_type": "reading",
                "description": "Read the FreeRTOS kernel guide on task states, priority inheritance, and ISR-safe APIs.",
                "resource_url": "https://www.freertos.org/Documentation/00-Overview",
                "estimated_hours": 5,
            },
            {
                "title": "Build a multi-task sensor + logger pipeline with queues",
                "task_type": "mini_project",
                "description": "Separate acquisition, processing, and UART telemetry tasks using bounded FreeRTOS queues.",
                "resource_url": "https://www.freertos.org/Documentation/02-Kernel/02-Kernel-features/02-Queues-mutexes-and-semaphores/01-Queues",
                "estimated_hours": 6,
            },
        ],
        "questions": [
            {
                "prompt": "Why do RTOS mutexes support priority inheritance while binary semaphores typically do not?",
                "options": [
                    "To prevent priority inversion when a low-priority task holds a shared resource",
                    "To allow ISRs to block inside a mutex",
                    "To reduce RAM stack size to zero",
                    "To replace hardware timers",
                ],
                "correct_index": 0,
                "explanation": "Priority inheritance temporarily boosts the lock holder's priority so a medium-priority task cannot starve a high-priority waiter.",
            },
            {
                "prompt": "Why must you call `xQueueSendFromISR` instead of `xQueueSend` inside an interrupt handler?",
                "options": [
                    "Regular APIs may attempt to block the calling task, which is illegal in ISR context",
                    "`xQueueSendFromISR` compresses queue items",
                    "`xQueueSend` only works for strings",
                    "ISRs run at lower priority than idle tasks",
                ],
                "correct_index": 0,
                "explanation": "Interrupt contexts cannot sleep/block waiting for queue space; `FromISR` variants never block.",
            },
        ],
    },
    {
        "slug": "can-bus",
        "name": "CAN Bus & Automotive Networking",
        "category": "Protocols",
        "description": "Differential signaling, arbitration IDs, bit timing, error frames, and DBC decoding.",
        "tasks": [
            {
                "title": "Learn CAN 2.0B frame format, arbitration, and termination",
                "task_type": "reading",
                "description": "Understand dominant vs recessive bits, 120-ohm termination, and error confinement.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/peripherals/twai.html",
                "estimated_hours": 4,
            },
            {
                "title": "Encode and decode CAN telemetry frames between two nodes",
                "task_type": "mini_project",
                "description": "Send periodic sensor frames with structured 11-bit IDs and handle bus-off recovery.",
                "resource_url": "https://docs.kernel.org/networking/can.html",
                "estimated_hours": 6,
            },
        ],
        "questions": [
            {
                "prompt": "In CAN bus arbitration, if Node A transmits ID `0x100` and Node B transmits ID `0x200` simultaneously, which node wins the bus?",
                "options": [
                    "Node B (`0x200`) because higher numbers have higher priority",
                    "Node A (`0x100`) because dominant 0 bits overwrite recessive 1 bits",
                    "Both frames collide and are destroyed",
                    "The node with faster baud rate wins",
                ],
                "correct_index": 1,
                "explanation": "CAN uses non-destructive bitwise arbitration where dominant `0` wins over recessive `1`, giving lower IDs higher priority.",
            },
            {
                "prompt": "What termination resistance is placed at each physical end of a high-speed CAN bus?",
                "options": ["10 ohms", "50 ohms", "120 ohms", "10 kilo-ohms"],
                "correct_index": 2,
                "explanation": "High-speed CAN twisted-pair cable has 120-ohm characteristic impedance and is terminated at both ends with 120-ohm resistors.",
            },
        ],
    },
    {
        "slug": "embedded-linux",
        "name": "Embedded Linux & Device Trees",
        "category": "Systems",
        "description": "Cross-compilation toolchains, U-Boot, Device Tree overlays, and `/dev` sysfs interfaces.",
        "tasks": [
            {
                "title": "Understand Linux Device Tree bindings and boot sequence",
                "task_type": "reading",
                "description": "Study bootloader -> kernel -> rootfs flow and `.dts`/`.dtsi` hardware descriptions.",
                "resource_url": "https://docs.kernel.org/devicetree/usage-model.html",
                "estimated_hours": 5,
            },
            {
                "title": "Cross-compile a userspace C tool reading `/dev/spidev` or `libgpiod`",
                "task_type": "practice",
                "description": "Use an ARM cross-compiler and verify binary architecture with `file` and `readelf`.",
                "resource_url": "https://docs.kernel.org/spi/spidev.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "What is the purpose of a Device Tree (`.dtb`) in Embedded Linux?",
                "options": [
                    "To store user login passwords",
                    "To describe non-discoverable board hardware to the kernel without hardcoding it in C",
                    "To compile Python bytecode to ARM assembly",
                    "To schedule systemd timers",
                ],
                "correct_index": 1,
                "explanation": "Device Trees decouple board-specific hardware addresses/IRQs from generic Linux kernel drivers.",
            },
            {
                "prompt": "Why is `/dev/gpiochip*` (`libgpiod`) preferred over legacy `/sys/class/gpio`?",
                "options": [
                    "Character device ioctls provide atomic multi-line control and clean ownership cleanup",
                    "Sysfs does not support output pins",
                    "libgpiod runs inside the bootloader",
                    "Sysfs requires Wi-Fi",
                ],
                "correct_index": 0,
                "explanation": "The character-device GPIO ABI supports bulk atomic operations and avoids race conditions in sysfs.",
            },
        ],
    },
    {
        "slug": "wireless-iot",
        "name": "BLE / Wi-Fi / MQTT IoT Connectivity",
        "category": "Protocols",
        "description": "BLE GATT profiles, MQTT pub/sub QoS, TLS basics, and reconnect backoff.",
        "tasks": [
            {
                "title": "Review MQTT topics, QoS 0/1/2, and Last Will messages",
                "task_type": "reading",
                "description": "Learn reliable telemetry delivery and exponential reconnect backoff on flaky links.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/protocols/mqtt.html",
                "estimated_hours": 4,
            },
            {
                "title": "Design a BLE GATT service exposing sensor notifications",
                "task_type": "practice",
                "description": "Define custom service/characteristic UUIDs and send notify packets on threshold change.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/bluetooth/esp_gatts.html",
                "estimated_hours": 5,
            },
        ],
        "questions": [
            {
                "prompt": "What does MQTT QoS 1 guarantee?",
                "options": [
                    "Fire-and-forget with no acknowledgment",
                    "At-least-once delivery using PUBACK acknowledgment",
                    "Zero bandwidth overhead",
                    "Hardware-level RF encryption",
                ],
                "correct_index": 1,
                "explanation": "QoS 1 guarantees a message arrives at least once by retrying until PUBACK is received.",
            },
            {
                "prompt": "In BLE GATT, how does a peripheral push updated sensor values without the central polling continuously?",
                "options": [
                    "Notifications or Indications on a subscribed characteristic",
                    "Broadcasting raw ARP packets",
                    "Resetting the radio after every read",
                    "Using UART flow control",
                ],
                "correct_index": 0,
                "explanation": "Once the client enables CCCD, the server sends asynchronous notifications or acknowledged indications.",
            },
        ],
    },
    {
        "slug": "unit-testing-firmware",
        "name": "Firmware Unit Testing & CI",
        "category": "Quality",
        "description": "Host-side testing with Unity/CMock, hardware abstraction seams, and GitHub Actions.",
        "tasks": [
            {
                "title": "Decouple firmware logic from hardware registers for host testing",
                "task_type": "reading",
                "description": "Apply dependency injection via function pointers/interfaces to run C tests on x86.",
                "resource_url": "https://docs.zephyrproject.org/latest/develop/test/ztest.html",
                "estimated_hours": 3,
            },
            {
                "title": "Automate C unit tests and compiler warnings in CI",
                "task_type": "practice",
                "description": "Run host unit tests with `-Werror` and address sanitizer (`-fsanitize=address`) in CI.",
                "resource_url": "https://docs.github.com/en/actions",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "How can you unit-test an I2C sensor parser without physical hardware attached?",
                "options": [
                    "You cannot test firmware without an oscilloscope",
                    "Abstract the I2C read/write function behind an interface and pass a fake/mock on the host",
                    "Disable compiler warnings",
                    "Run tests only on production boards",
                ],
                "correct_index": 1,
                "explanation": "Separating protocol/driver math from register I/O allows fast, deterministic host-side unit tests.",
            },
            {
                "prompt": "What does compiling host tests with `-fsanitize=address,undefined` detect?",
                "options": [
                    "Out-of-bounds memory accesses, use-after-free, and undefined behavior",
                    "PCB trace capacitance",
                    "Battery discharge curves",
                    "Slow network DNS lookups",
                ],
                "correct_index": 0,
                "explanation": "ASan and UBSan catch subtle C memory bugs during host execution before flashing hardware.",
            },
        ],
    },
    {
        "slug": "power-optimization",
        "name": "Low-Power Sleep Modes & Battery Design",
        "category": "Hardware",
        "description": "Active vs deep-sleep current budgets, wake-up sources, and peripheral power gating.",
        "tasks": [
            {
                "title": "Calculate an IoT node battery life budget",
                "task_type": "reading",
                "description": "Model sleep current, wake duration, radio TX spikes, and duty-cycle average current.",
                "resource_url": "https://docs.espressif.com/projects/esp-idf/en/stable/esp32/api-reference/system/sleep_modes.html",
                "estimated_hours": 3,
            },
            {
                "title": "Configure RTC timer wake-up and disable unused GPIO clocks",
                "task_type": "practice",
                "description": "Verify deep-sleep wake flow and avoid floating inputs that leak microamps.",
                "resource_url": "https://docs.zephyrproject.org/latest/services/pm/index.html",
                "estimated_hours": 4,
            },
        ],
        "questions": [
            {
                "prompt": "Why can leaving unused CMOS GPIO pins floating increase sleep current?",
                "options": [
                    "Floating gates drift near mid-rail, causing shoot-through current in input buffers",
                    "Floating pins radiate Wi-Fi signals",
                    "Floating pins erase flash sectors",
                    "Floating pins double the RTC clock speed",
                ],
                "correct_index": 0,
                "explanation": "Input buffers biased near VDD/2 conduct continuously; unused pins should be analog-disabled or pulled deterministically.",
            },
            {
                "prompt": "If a sensor node draws 20 mA for 1 second every 100 seconds and 10 uA during sleep, what dominates average power?",
                "options": [
                    "The 10 uA sleep current",
                    "The 200 uA average active wake burst (20 mA * 1%)",
                    "Both are equal at 10 mA",
                    "Neither affects battery capacity",
                ],
                "correct_index": 1,
                "explanation": "Active duty cycle (20 mA * 0.01 = 200 uA) is 20x larger than the 10 uA sleep floor.",
            },
        ],
    },
]
