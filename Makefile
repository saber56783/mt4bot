# Makefile for UP-COUNTER TIMER Assembly Project
# Supports multiple assemblers: MASM, NASM, TASM

.PHONY: all clean help build-masm build-nasm build-tasm

# Default assembler (can be overridden: make ASM=nasm)
ASM ?= nasm

# Output directory
OUT_DIR ?= bin
OBJ_DIR ?= obj

# Source files
ASM_FILES := timer_counter.asm

# Default target
all: build-$(ASM)

help:
	@echo "UP-COUNTER TIMER Assembly Project"
	@echo "=================================="
	@echo ""
	@echo "Available targets:"
	@echo "  make build-nasm    - Build using NASM assembler"
	@echo "  make build-masm    - Build using MASM assembler"
	@echo "  make build-tasm    - Build using TASM assembler"
	@echo "  make clean         - Remove build artifacts"
	@echo "  make help          - Show this help message"
	@echo ""
	@echo "Usage examples:"
	@echo "  make ASM=nasm      - Build with NASM (default)"
	@echo "  make ASM=masm      - Build with MASM"
	@echo "  make ASM=tasm      - Build with TASM"
	@echo "  make clean         - Clean up generated files"
	@echo ""

# Create output directories
$(OUT_DIR):
	@mkdir -p $(OUT_DIR)

$(OBJ_DIR):
	@mkdir -p $(OBJ_DIR)

# NASM Build
build-nasm: $(OUT_DIR) $(OBJ_DIR)
	@echo "Building with NASM assembler..."
	@if command -v nasm &> /dev/null; then \
		nasm -f bin -o $(OUT_DIR)/timer.com timer_counter.asm; \
		echo "✓ Successfully compiled: $(OUT_DIR)/timer.com"; \
		ls -lh $(OUT_DIR)/timer.com; \
	else \
		echo "Error: NASM not found. Install with: apt-get install nasm"; \
		exit 1; \
	fi

# MASM Build (Microsoft Macro Assembler)
build-masm: $(OUT_DIR) $(OBJ_DIR)
	@echo "Building with MASM assembler..."
	@if command -v masm &> /dev/null; then \
		masm timer_counter.asm $(OBJ_DIR)/timer.obj ,$(OUT_DIR)/timer.lst; \
		link $(OBJ_DIR)/timer.obj -o $(OUT_DIR)/timer.exe; \
		echo "✓ Successfully compiled: $(OUT_DIR)/timer.exe"; \
		ls -lh $(OUT_DIR)/timer.exe; \
	else \
		echo "Error: MASM not found."; \
		exit 1; \
	fi

# TASM Build (Turbo Assembler)
build-tasm: $(OUT_DIR) $(OBJ_DIR)
	@echo "Building with TASM assembler..."
	@if command -v tasm &> /dev/null; then \
		tasm /m /zi timer_counter.asm $(OBJ_DIR)/timer.obj; \
		tlink /v $(OBJ_DIR)/timer.obj -o $(OUT_DIR)/timer.exe; \
		echo "✓ Successfully compiled: $(OUT_DIR)/timer.exe"; \
		ls -lh $(OUT_DIR)/timer.exe; \
	else \
		echo "Error: TASM not found."; \
		exit 1; \
	fi

# Clean build artifacts
clean:
	@echo "Cleaning build artifacts..."
	@rm -rf $(OUT_DIR) $(OBJ_DIR)
	@rm -f *.lst *.map *.sym
	@echo "✓ Clean complete"

# Install dependencies for build
install-deps:
	@echo "Installing assembler dependencies..."
	@if [ -f /etc/debian_version ]; then \
		sudo apt-get update && sudo apt-get install -y nasm; \
	else \
		echo "Please install NASM manually on your system"; \
	fi

# Verify build environment
check-env:
	@echo "Checking build environment..."
	@echo -n "NASM: " && (command -v nasm &> /dev/null && echo "✓ Found" || echo "✗ Not found")
	@echo -n "MASM: " && (command -v masm &> /dev/null && echo "✓ Found" || echo "✗ Not found")
	@echo -n "TASM: " && (command -v tasm &> /dev/null && echo "✓ Found" || echo "✗ Not found")

# List generated files
list:
	@echo "Generated files:"
	@find $(OUT_DIR) -type f 2>/dev/null || echo "  (No build output yet)"

# View assembly source
view:
	@less timer_counter.asm

# Create distribution package
dist: clean
	@echo "Creating distribution package..."
	@tar -czf timer-up-counter.tar.gz *.asm *.md *.inc Makefile
	@echo "✓ Created timer-up-counter.tar.gz"

.DEFAULT_GOAL := help
