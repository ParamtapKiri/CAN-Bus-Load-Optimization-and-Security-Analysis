echo "=================================================================="
echo "CAN BUS SECURITY - CLEANUP UTILITY"
echo "=================================================================="
echo ""
echo "This script will help you clean up experiment data"
echo ""
echo "Options:"
echo "  1) Clean all experiment logs (keep source code)"
echo "  2) Clean specific experiment directory"
echo "  3) Clean everything except source code"
echo "  4) Full reset (removes everything including venv)"
echo "  5) Cancel"
echo ""
read -p "Select option (1-5): " option

case $option in
    1)
        echo ""
        echo "Cleaning all experiment logs..."
        read -p "Are you sure? This will delete all data in logs/ (y/n): " confirm
        if [ "$confirm" = "y" ]; then
            rm -rf logs/*
            echo "✓ Experiment logs cleaned"
            mkdir -p logs
        else
            echo "Cancelled"
        fi
        ;;
    
    2)
        echo ""
        echo "Available experiment directories:"
        find logs -type d -name "exp*_20*" | nl
        echo ""
        read -p "Enter directory path to delete: " dir_path
        if [ -d "$dir_path" ]; then
            read -p "Delete $dir_path? (y/n): " confirm
            if [ "$confirm" = "y" ]; then
                rm -rf "$dir_path"
                echo "✓ Deleted $dir_path"
            else
                echo "Cancelled"
            fi
        else
            echo "Directory not found: $dir_path"
        fi
        ;;
    
    3)
        echo ""
        echo "This will clean:"
        echo "  - logs/"
        echo "  - results/"
        echo "  - plots/"
        echo "  - data/"
        echo "  - __pycache__/"
        echo "  - *.pyc files"
        echo ""
        read -p "Are you sure? (y/n): " confirm
        if [ "$confirm" = "y" ]; then
            rm -rf logs/*
            rm -rf results/*
            rm -rf plots/*
            rm -rf data/*
            find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null
            find . -type f -name "*.pyc" -delete
            echo "✓ Cleaned all data (source code preserved)"
            
            # Recreate directories
            mkdir -p logs results plots data
        else
            echo "Cancelled"
        fi
        ;;
    
    4)
        echo ""
        echo "⚠ WARNING: FULL RESET ⚠"
        echo ""
        echo "This will remove EVERYTHING including:"
        echo "  - Virtual environment"
        echo "  - All experiment data"
        echo "  - All generated files"
        echo ""
        echo "Source .py files will be preserved"
        echo ""
        read -p "Type 'RESET' to confirm: " confirm
        if [ "$confirm" = "RESET" ]; then
            rm -rf venv/
            rm -rf logs/
            rm -rf results/
            rm -rf plots/
            rm -rf data/
            rm -rf __pycache__/
            rm -f .setup_complete
            find . -type f -name "*.pyc" -delete
            find . -type f -name "*.log" -delete
            
            echo "✓ Full reset complete"
            echo ""
            echo "To start over, run: ./00_master_setup.sh"
        else
            echo "Cancelled"
        fi
        ;;
    
    5)
        echo "Cancelled"
        ;;
    
    *)
        echo "Invalid option"
        ;;
esac

echo ""
echo "=================================================================="