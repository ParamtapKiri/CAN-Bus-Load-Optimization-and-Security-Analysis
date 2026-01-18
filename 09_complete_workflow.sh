echo "=================================================================="
echo "CAN BUS SECURITY RESEARCH - COMPLETE WORKFLOW"
echo "=================================================================="
echo ""
echo "This script will execute the COMPLETE research workflow:"
echo ""
echo "  Phase 1: Environment Setup (5-10 minutes)"
echo "  Phase 2: Quick Functionality Test (5 minutes)"
echo "  Phase 3: Full Experimental Campaign (45-60 minutes)"
echo "  Phase 4: Comprehensive Analysis (10-15 minutes)"
echo "  Phase 5: Results Compilation (5 minutes)"
echo "  Phase 6: Paper and Presentation Generation (2 minutes)"
echo ""
echo "Total estimated time: 70-100 minutes"
echo ""
read -p "Do you want to proceed with the complete workflow? (y/n): " confirm

if [ "$confirm" != "y" ]; then
    echo "Workflow cancelled"
    exit 0
fi

# Track overall start time
workflow_start=$(date +%s)

# Create master log
master_log="logs/master_workflow_$(date +%Y%m%d_%H%M%S).log"
mkdir -p logs

exec > >(tee -a "$master_log") 2>&1

echo ""
echo "Master log: $master_log"
echo ""

# Phase 1: Setup
echo "=================================================================="
echo "PHASE 1: ENVIRONMENT SETUP"
echo "=================================================================="
phase_start=$(date +%s)

if [ ! -f ".setup_complete" ]; then
    ./00_master_setup.sh
    if [ $? -ne 0 ]; then
        echo "Setup failed!"
        exit 1
    fi
else
    echo "Setup already complete (found .setup_complete marker)"
    echo "Skipping to next phase..."
fi

phase_end=$(date +%s)
phase_duration=$((phase_end - phase_start))
echo "Phase 1 complete in $phase_duration seconds"
echo ""

# Phase 2: Quick Test
echo "=================================================================="
echo "PHASE 2: QUICK FUNCTIONALITY TEST"
echo "=================================================================="
read -p "Run quick test? (y/n, recommended): " run_test

if [ "$run_test" = "y" ]; then
    phase_start=$(date +%s)
    
    ./03_quick_test.sh
    
    if [ $? -ne 0 ]; then
        echo "Quick test failed!"
        read -p "Continue anyway? (y/n): " continue_anyway
        if [ "$continue_anyway" != "y" ]; then
            exit 1
        fi
    fi
    
    phase_end=$(date +%s)
    phase_duration=$((phase_end - phase_start))
    echo "Phase 2 complete in $phase_duration seconds"
else
    echo "Quick test skipped"
fi
echo ""

# Phase 3: Full Experiments
echo "=================================================================="
echo "PHASE 3: FULL EXPERIMENTAL CAMPAIGN"
echo "=================================================================="
echo "This will run all 4 experiments (45-60 minutes)"
read -p "Proceed with full experiments? (y/n): " run_experiments

if [ "$run_experiments" = "y" ]; then
    phase_start=$(date +%s)
    
    ./01_run_all_experiments.sh
    
    if [ $? -ne 0 ]; then
        echo "Experiments failed!"
        exit 1
    fi
    
    phase_end=$(date +%s)
    phase_duration=$((phase_end - phase_start))
    echo "Phase 3 complete in $((phase_duration / 60)) minutes $((phase_duration % 60)) seconds"
else
    echo "Experiments skipped"
    echo "Note: Remaining phases require experiment results"
    exit 0
fi
echo ""

# Phase 4: Analysis
echo "=================================================================="
echo "PHASE 4: COMPREHENSIVE ANALYSIS"
echo "=================================================================="
phase_start=$(date +%s)

./02_analyze_all_results.sh

if [ $? -ne 0 ]; then
    echo "Analysis failed!"
    exit 1
fi

phase_end=$(date +%s)
phase_duration=$((phase_end - phase_start))
echo "Phase 4 complete in $phase_duration seconds"
echo ""

# Phase 5: Compilation
echo "=================================================================="
echo "PHASE 5: RESULTS COMPILATION"
echo "=================================================================="
phase_start=$(date +%s)

./06_compile_results.sh

if [ $? -ne 0 ]; then
    echo "Compilation failed!"
    exit 1
fi

# Find the most recent compiled results directory
compiled_dir=$(ls -td results/compiled_results_* 2>/dev/null | head -1)

phase_end=$(date +%s)
phase_duration=$((phase_end - phase_start))
echo "Phase 5 complete in $phase_duration seconds"
echo ""

# Phase 6: Paper and Presentation
echo "=================================================================="
echo "PHASE 6: PAPER AND PRESENTATION GENERATION"
echo "=================================================================="
phase_start=$(date +%s)

if [ -n "$compiled_dir" ]; then
    source venv/bin/activate
    
    echo "Generating paper template..."
    python 07_generate_paper_sections.py "$compiled_dir"
    
    echo "Generating presentation..."
    python 08_generate_presentation.py "$compiled_dir"
    
    phase_end=$(date +%s)
    phase_duration=$((phase_end - phase_start))
    echo "Phase 6 complete in $phase_duration seconds"
else
    echo "No compiled results directory found, skipping paper generation"
fi
echo ""

# Calculate total time
workflow_end=$(date +%s)
total_duration=$((workflow_end - workflow_start))
total_minutes=$((total_duration / 60))
total_seconds=$((total_duration % 60))

# Final summary
echo "=================================================================="
echo "COMPLETE WORKFLOW FINISHED"
echo "=================================================================="
echo ""
echo "Total execution time: $total_minutes minutes $total_seconds seconds"
echo ""
echo "Generated outputs:"
echo "  - Experiment data: logs/exp*/"
echo "  - Compiled results: $compiled_dir"
echo "  - Paper template: $compiled_dir/complete_paper_template.tex"
echo "  - Presentation: $compiled_dir/presentation.tex"
echo "  - Master log: $master_log"
echo ""
echo "Next steps:"
echo "  1. Review experiment results in $compiled_dir/analysis_summary.txt"
echo "  2. Check plots in $compiled_dir/plots/"
echo "  3. Edit paper template and fill in [To be filled] sections"
echo "  4. Compile LaTeX documents:"
echo "     cd $compiled_dir"
echo "     pdflatex complete_paper_template.tex"
echo "     pdflatex presentation.tex"
echo ""
echo "=================================================================="
echo "Research project complete!"
echo "=================================================================="