#!/bin/bash

#===============================================================================
# UP-COUNTER TIMER - Build Script
# This script compiles the assembly code using available assemblers
#===============================================================================

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
PROJECT_NAME="UP-COUNTER TIMER"
VERSION="1.0"
ASM_FILE="timer_counter.asm"
OUT_DIR="bin"
OBJ_DIR="obj"

# Functions
print_header() {
    echo "============================================================"
    echo "  $PROJECT_NAME v$VERSION"
    echo "  Build Script"
    echo "============================================================"
    echo ""
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_info() {
    echo -e "${YELLOW}ℹ $1${NC}"
}

create_dirs() {
    mkdir -p "$OUT_DIR"
    mkdir -p "$OBJ_DIR"
    print_success "Created output directories"
}

check_assembler() {
    local asm=$1
    if command -v "$asm" &> /dev/null; then
        print_success "Found $asm assembler"
        return 0
    else
        print_error "$asm assembler not found"
        return 1
    fi
}

build_nasm() {
    print_info "Building with NASM..."
    
    if ! check_assembler nasm; then
        return 1
    fi
    
    # Build as COM file (x86 real mode)
    if nasm -f bin -o "$OUT_DIR/timer.com" "$ASM_FILE"; then
        print_success "Compiled to $OUT_DIR/timer.com"
        ls -lh "$OUT_DIR/timer.com"
        return 0
    else
        print_error "NASM compilation failed"
        return 1
    fi
}

build_masm() {
    print_info "Building with MASM..."
    
    if ! check_assembler masm; then
        return 1
    fi
    
    # Compile with MASM
    if masm "$ASM_FILE" "$OBJ_DIR/timer.obj" ,"$OUT_DIR/timer.lst"; then
        print_success "Compiled with MASM"
        
        # Link the object file
        if link "$OBJ_DIR/timer.obj" -o "$OUT_DIR/timer.exe"; then
            print_success "Linked to $OUT_DIR/timer.exe"
            ls -lh "$OUT_DIR/timer.exe"
            return 0
        else
            print_error "Linking failed"
            return 1
        fi
    else
        print_error "MASM compilation failed"
        return 1
    fi
}

build_tasm() {
    print_info "Building with TASM..."
    
    if ! check_assembler tasm; then
        return 1
    fi
    
    # Compile with TASM
    if tasm /m /zi "$ASM_FILE" "$OBJ_DIR/timer.obj"; then
        print_success "Compiled with TASM"
        
        # Link the object file
        if tlink /v "$OBJ_DIR/timer.obj" -o "$OUT_DIR/timer.exe"; then
            print_success "Linked to $OUT_DIR/timer.exe"
            ls -lh "$OUT_DIR/timer.exe"
            return 0
        else
            print_error "Linking failed"
            return 1
        fi
    else
        print_error "TASM compilation failed"
        return 1
    fi
}

list_assemblers() {
    echo ""
    echo "Available assemblers:"
    echo ""
    if check_assembler nasm &> /dev/null; then
        echo "  1. NASM ($(nasm -version | head -1))"
    fi
    if check_assembler masm &> /dev/null; then
        echo "  2. MASM"
    fi
    if check_assembler tasm &> /dev/null; then
        echo "  3. TASM"
    fi
    echo ""
}

install_deps() {
    print_info "Installing dependencies..."
    
    if [ -f /etc/debian_version ]; then
        print_info "Detected Debian-based system"
        sudo apt-get update
        sudo apt-get install -y nasm
        print_success "Dependencies installed"
    elif [ -f /etc/redhat-release ]; then
        print_info "Detected RedHat-based system"
        sudo yum install -y nasm
        print_success "Dependencies installed"
    else
        print_warning "Unknown Linux distribution"
        print_warning "Please install NASM manually"
        return 1
    fi
}

show_help() {
    cat << EOF
UP-COUNTER TIMER Build Script

Usage: $0 [OPTIONS]

Options:
    -h, --help          Show this help message
    -n, --nasm          Build with NASM assembler
    -m, --masm          Build with MASM assembler
    -t, --tasm          Build with TASM assembler
    -a, --auto          Auto-detect and use available assembler (default)
    -c, --clean         Clean build artifacts
    -l, --list          List available assemblers
    -i, --install       Install build dependencies
    -v, --version       Show version information

Examples:
    $0                  # Build with auto-detected assembler
    $0 --nasm          # Build with NASM
    $0 --clean         # Clean build output
    $0 --install       # Install dependencies

EOF
}

show_version() {
    echo "$PROJECT_NAME v$VERSION"
}

clean_build() {
    print_info "Cleaning build artifacts..."
    rm -rf "$OUT_DIR" "$OBJ_DIR"
    rm -f *.lst *.map *.sym
    print_success "Clean complete"
}

build_auto() {
    print_info "Auto-detecting assembler..."
    
    if check_assembler nasm &> /dev/null; then
        build_nasm
        return $?
    elif check_assembler masm &> /dev/null; then
        build_masm
        return $?
    elif check_assembler tasm &> /dev/null; then
        build_tasm
        return $?
    else
        print_error "No assembler found"
        print_info "Please install NASM: apt-get install nasm"
        return 1
    fi
}

# Main script
main() {
    print_header
    
    # Parse arguments
    if [ $# -eq 0 ]; then
        # No arguments - auto build
        create_dirs
        build_auto
    else
        case "$1" in
            -h|--help)
                show_help
                ;;
            -v|--version)
                show_version
                ;;
            -n|--nasm)
                create_dirs
                build_nasm
                ;;
            -m|--masm)
                create_dirs
                build_masm
                ;;
            -t|--tasm)
                create_dirs
                build_tasm
                ;;
            -a|--auto)
                create_dirs
                build_auto
                ;;
            -c|--clean)
                clean_build
                ;;
            -l|--list)
                list_assemblers
                ;;
            -i|--install)
                install_deps
                ;;
            *)
                print_error "Unknown option: $1"
                show_help
                exit 1
                ;;
        esac
    fi
    
    # Exit status
    local exit_code=$?
    echo ""
    if [ $exit_code -eq 0 ]; then
        print_success "Build completed successfully"
        if [ -d "$OUT_DIR" ]; then
            echo ""
            echo "Output files:"
            ls -lh "$OUT_DIR/"* 2>/dev/null || true
        fi
    else
        print_error "Build failed (exit code: $exit_code)"
    fi
    
    exit $exit_code
}

# Run main function
main "$@"
