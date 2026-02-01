"""
AI-Powered Strategy Analysis
Analyzes discovered trading strategies using Claude AI to generate plain-English explanations,
identify weaknesses, and suggest improvements.

Usage:
    python execution/analyze_strategy_with_ai.py --category crypto --timeframe H1
    python execution/analyze_strategy_with_ai.py --category commodities --timeframe H4
    python execution/analyze_strategy_with_ai.py --file StrategyFactory/reports/backtest_results_crypto_H1.json
    python execution/analyze_strategy_with_ai.py --category crypto --timeframe H1 --output ./output/ai_analysis/crypto_h1_analysis.md
"""
import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import os

try:
    from anthropic import Anthropic
except ImportError:
    Anthropic = None

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger("AIStrategyAnalyzer")

PROJECT_ROOT = Path(__file__).parent.parent


def load_json(filepath: Path) -> Optional[Dict]:
    """Load JSON data safely."""
    if not filepath.exists():
        logger.error(f"File not found: {filepath}")
        return None
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading {filepath}: {e}")
        return None


def load_strategy_data(filepath: Path) -> Optional[Tuple[List[Dict], str]]:
    """
    Load strategy data from either discovery candidates or backtest results JSON.

    Args:
        filepath: Path to JSON file containing strategy data

    Returns:
        Tuple of (list of strategy dictionaries, data_type) where data_type is
        'backtest' or 'discovery', or None if loading fails
    """
    data = load_json(filepath)
    if not data:
        return None

    # Determine data type and extract strategies
    strategies = []
    data_type = None

    if isinstance(data, dict):
        # Backtest results format
        if 'results' in data:
            strategies = data.get('results', [])
            data_type = 'backtest'
        # Discovery candidates format
        elif 'strategies' in data:
            strategies = data.get('strategies', [])
            data_type = 'discovery'
        # Legacy list format wrapped in dict
        elif 'count' in data and isinstance(data.get('count'), int):
            strategies = data.get('strategies', [])
            data_type = 'discovery'
    elif isinstance(data, list):
        # Direct list of strategies
        strategies = data
        # Infer type from strategy structure
        if strategies and 'exit_params' in strategies[0]:
            data_type = 'backtest'
        else:
            data_type = 'discovery'

    if not strategies:
        logger.warning(f"No strategies found in {filepath}")
        return [], data_type or 'unknown'

    logger.debug(f"Loaded {len(strategies)} strategies of type '{data_type}'")
    return strategies, data_type


def extract_strategy_context(strategy: Dict, data_type: str) -> Dict:
    """
    Extract relevant context from a strategy for AI analysis.

    Args:
        strategy: Strategy dictionary from discovery or backtest results
        data_type: Either 'backtest' or 'discovery' indicating data format

    Returns:
        Dictionary with extracted context including composition, metrics, and parameters
    """
    context = {
        'symbol': strategy.get('symbol', 'Unknown'),
        'timeframe': strategy.get('timeframe', 'Unknown'),
        'composition': {},
        'metrics': {},
        'parameters': {},
        'data_source': data_type
    }

    # Extract indicator composition
    if data_type == 'discovery':
        # Discovery format has nested indicator details
        for indicator_type in ['trigger', 'confirmation', 'baseline', 'volume', 'exit']:
            indicator = strategy.get(indicator_type)
            if indicator and isinstance(indicator, dict):
                context['composition'][indicator_type] = {
                    'name': indicator.get('name', 'None'),
                    'params': indicator.get('params', {}),
                    'signal_type': indicator.get('signal_type'),
                    'threshold': indicator.get('threshold')
                }
            elif indicator:
                # Sometimes indicators are just names
                context['composition'][indicator_type] = {'name': str(indicator)}
            else:
                context['composition'][indicator_type] = {'name': 'None'}

        # Extract discovery metrics - can be in 'score' object or at top level
        score = strategy.get('score', {})
        if isinstance(score, dict) and score:
            # Volume analysis format with nested score object
            context['metrics'] = {
                'win_rate': score.get('win_rate', 0),
                'average_score': score.get('average_score', 0),
                'profit_factor': score.get('profit_factor', 0),
                'signal_count': score.get('signal_count', 0),
                'alignment_rate': score.get('alignment_rate', 0)
            }
        else:
            # Discovery candidates format with top-level metrics
            context['metrics'] = {
                'win_rate': strategy.get('discovery_win_rate', 0),
                'average_score': strategy.get('discovery_score', 0),
                'profit_factor': strategy.get('discovery_pf', 0),
                'signal_count': strategy.get('discovery_trades', 0),
                'alignment_rate': 0  # Not available in this format
            }

        # Extract risk parameters
        risk = strategy.get('risk', {})
        if isinstance(risk, dict):
            context['parameters']['risk'] = {
                'atr_period': risk.get('atr_period', 14),
                'atr_multiplier_sl': risk.get('atr_multiplier_sl', 1.5),
                'position_size_pct': risk.get('position_size_pct', 0.02)
            }

    elif data_type == 'backtest':
        # Backtest format has flat indicator names
        for indicator_type in ['trigger', 'confirmation', 'baseline', 'volume', 'exit']:
            indicator_name = strategy.get(indicator_type, 'None')
            context['composition'][indicator_type] = {'name': str(indicator_name)}

        # Extract exit parameters
        exit_params = strategy.get('exit_params', {})
        if exit_params:
            context['parameters']['exit'] = exit_params

        # Extract backtest metrics
        context['metrics'] = {
            'trades': strategy.get('trades', 0),
            'win_rate': strategy.get('win_rate', 0),
            'profit_factor': strategy.get('profit_factor', 0),
            'total_pips': strategy.get('total_pips', 0),
            'sharpe_ratio': strategy.get('sharpe_ratio', 0),
            'max_drawdown_pct': strategy.get('max_drawdown_pct', 0),
            # Out-of-sample metrics
            'os_pips': strategy.get('os_pips', 0),
            'os_win_rate': strategy.get('os_win_rate', 0),
            # Monte Carlo stress test
            'mc_risk_of_ruin': strategy.get('mc_risk_of_ruin', 0),
            'mc_max_dd_95': strategy.get('mc_max_dd_95', 0)
        }

        # Extract news filter setting
        context['parameters']['news_filter'] = strategy.get('news_filter', False)

    return context


def aggregate_strategy_contexts(strategies: List[Dict], data_type: str) -> Dict:
    """
    Aggregate multiple strategies into a summary context for AI analysis.

    Args:
        strategies: List of strategy dictionaries
        data_type: Either 'backtest' or 'discovery'

    Returns:
        Aggregated context with summary statistics and individual strategy details
    """
    if not strategies:
        return {'count': 0, 'strategies': []}

    contexts = [extract_strategy_context(s, data_type) for s in strategies]

    # Calculate aggregate metrics
    total_count = len(contexts)

    if data_type == 'backtest':
        total_trades = sum(c['metrics'].get('trades', 0) for c in contexts)
        avg_win_rate = sum(c['metrics'].get('win_rate', 0) for c in contexts) / total_count
        avg_pf = sum(c['metrics'].get('profit_factor', 0) for c in contexts) / total_count
        avg_sharpe = sum(c['metrics'].get('sharpe_ratio', 0) for c in contexts) / total_count
        profitable_count = sum(1 for c in contexts if c['metrics'].get('profit_factor', 0) > 1.0)

        aggregate = {
            'count': total_count,
            'total_trades': total_trades,
            'avg_win_rate': avg_win_rate,
            'avg_profit_factor': avg_pf,
            'avg_sharpe_ratio': avg_sharpe,
            'profitable_strategies': profitable_count,
            'data_type': data_type
        }
    else:  # discovery
        avg_win_rate = sum(c['metrics'].get('win_rate', 0) for c in contexts) / total_count
        avg_score = sum(c['metrics'].get('average_score', 0) for c in contexts) / total_count
        total_signals = sum(c['metrics'].get('signal_count', 0) for c in contexts)
        profitable_count = sum(1 for c in contexts if c['metrics'].get('profit_factor', 0) > 1.0)

        aggregate = {
            'count': total_count,
            'avg_win_rate': avg_win_rate,
            'avg_score': avg_score,
            'total_signals': total_signals,
            'profitable_strategies': profitable_count,
            'data_type': data_type
        }

    aggregate['strategies'] = contexts

    return aggregate


def get_anthropic_api_key() -> Optional[str]:
    """
    Retrieve Anthropic API key from environment variable.

    Returns:
        API key string if found, None otherwise
    """
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if not api_key:
        logger.error("ANTHROPIC_API_KEY environment variable not set")
        logger.error("Please set the API key in your .env file or environment")
        return None
    return api_key


def build_analysis_prompt(aggregated_context: Dict, data_type: str) -> str:
    """
    Build comprehensive prompt for Claude API based on strategy context.

    Args:
        aggregated_context: Aggregated strategy data with metrics and composition
        data_type: Either 'backtest' or 'discovery'

    Returns:
        Formatted prompt string for Claude API
    """
    strategies = aggregated_context.get('strategies', [])
    count = aggregated_context.get('count', 0)

    if count == 0:
        return "No strategies to analyze."

    # Build prompt header
    prompt = "# Trading Strategy Analysis Request\n\n"
    prompt += "You are an expert quantitative trading analyst specializing in NNFX (No Nonsense Forex) strategies. "
    prompt += "Analyze the following trading strategy data and provide insights in plain English that a retail trader can understand.\n\n"

    # Add aggregate statistics
    prompt += "## Portfolio Summary\n\n"
    prompt += f"- **Total Strategies**: {count}\n"
    prompt += f"- **Profitable Strategies**: {aggregated_context.get('profitable_strategies', 0)}\n"

    if data_type == 'backtest':
        prompt += f"- **Total Trades**: {aggregated_context.get('total_trades', 0)}\n"
        prompt += f"- **Average Win Rate**: {aggregated_context.get('avg_win_rate', 0):.2%}\n"
        prompt += f"- **Average Profit Factor**: {aggregated_context.get('avg_profit_factor', 0):.2f}\n"
        prompt += f"- **Average Sharpe Ratio**: {aggregated_context.get('avg_sharpe_ratio', 0):.2f}\n"
    else:
        prompt += f"- **Total Signals**: {aggregated_context.get('total_signals', 0)}\n"
        prompt += f"- **Average Win Rate**: {aggregated_context.get('avg_win_rate', 0):.2%}\n"
        prompt += f"- **Average Discovery Score**: {aggregated_context.get('avg_score', 0):.2f}\n"

    prompt += "\n## Individual Strategy Details\n\n"

    # Add individual strategy details (limit to top 10 for brevity)
    top_strategies = sorted(
        strategies,
        key=lambda s: s['metrics'].get('profit_factor', 0) if data_type == 'backtest' else s['metrics'].get('average_score', 0),
        reverse=True
    )[:10]

    for idx, strategy in enumerate(top_strategies, 1):
        prompt += f"### Strategy {idx}: {strategy['symbol']} ({strategy['timeframe']})\n\n"
        prompt += "**Composition:**\n"

        composition = strategy.get('composition', {})
        for indicator_type in ['trigger', 'confirmation', 'baseline', 'volume', 'exit']:
            indicator = composition.get(indicator_type, {})
            if isinstance(indicator, dict):
                name = indicator.get('name', 'None')
                params = indicator.get('params', {})
                if params and name != 'None':
                    prompt += f"- **{indicator_type.capitalize()}**: {name} {params}\n"
                else:
                    prompt += f"- **{indicator_type.capitalize()}**: {name}\n"
            else:
                prompt += f"- **{indicator_type.capitalize()}**: {indicator}\n"

        prompt += "\n**Performance:**\n"
        metrics = strategy['metrics']

        if data_type == 'backtest':
            prompt += f"- Trades: {metrics.get('trades', 0)}\n"
            prompt += f"- Win Rate: {metrics.get('win_rate', 0):.2%}\n"
            prompt += f"- Profit Factor: {metrics.get('profit_factor', 0):.2f}\n"
            prompt += f"- Total Pips: {metrics.get('total_pips', 0):.0f}\n"
            prompt += f"- Sharpe Ratio: {metrics.get('sharpe_ratio', 0):.2f}\n"
            prompt += f"- Max Drawdown: {metrics.get('max_drawdown_pct', 0):.2%}\n"

            # Out-of-sample validation
            if metrics.get('os_pips') is not None:
                prompt += f"- Out-of-Sample Pips: {metrics.get('os_pips', 0):.0f}\n"
                prompt += f"- Out-of-Sample Win Rate: {metrics.get('os_win_rate', 0):.2%}\n"

            # Monte Carlo stress test
            if metrics.get('mc_risk_of_ruin') is not None:
                prompt += f"- Monte Carlo Risk of Ruin: {metrics.get('mc_risk_of_ruin', 0):.2%}\n"
                prompt += f"- Monte Carlo 95% Max DD: {metrics.get('mc_max_dd_95', 0):.2%}\n"
        else:
            prompt += f"- Signal Count: {metrics.get('signal_count', 0)}\n"
            prompt += f"- Win Rate: {metrics.get('win_rate', 0):.2%}\n"
            prompt += f"- Discovery Score: {metrics.get('average_score', 0):.2f}\n"
            prompt += f"- Profit Factor: {metrics.get('profit_factor', 0):.2f}\n"
            if metrics.get('alignment_rate', 0) > 0:
                prompt += f"- Alignment Rate: {metrics.get('alignment_rate', 0):.2%}\n"

        prompt += "\n"

    # Add analysis request
    prompt += "\n## Analysis Request\n\n"
    prompt += "Please provide a comprehensive analysis covering:\n\n"
    prompt += "1. **Plain-English Explanation**: Explain how these strategies work and why they might be profitable. "
    prompt += "What market conditions do they exploit? What is the core trading logic?\n\n"
    prompt += "2. **Weakness Identification**: Identify potential weaknesses, risks, or failure modes. "
    prompt += "Under what market conditions would these strategies likely fail? What are the vulnerabilities?\n\n"
    prompt += "3. **Improvement Suggestions**: Based on the metrics and composition, suggest specific improvements. "
    prompt += "What indicators could be added, removed, or optimized? What risk management adjustments would help?\n\n"
    prompt += "4. **Market Regime Analysis**: Analyze which market regimes (trending, ranging, high volatility, low volatility) "
    prompt += "these strategies are likely suited for and which they should avoid.\n\n"

    if data_type == 'backtest':
        prompt += "5. **Out-of-Sample & Stress Test Review**: Comment on the out-of-sample performance and Monte Carlo stress test results. "
        prompt += "Are there any red flags indicating overfitting or excessive risk?\n\n"

    prompt += "Please structure your response with clear headings and bullet points. "
    prompt += "Write for a retail trader who understands basic trading concepts but may not be familiar with advanced statistics."

    return prompt


def analyze_with_claude(prompt: str, api_key: str) -> Optional[str]:
    """
    Call Claude API to analyze strategy data.

    Args:
        prompt: Formatted prompt with strategy context
        api_key: Anthropic API key

    Returns:
        AI-generated analysis text, or None if API call fails
    """
    if Anthropic is None:
        logger.error("Anthropic library not installed. Run: pip install anthropic")
        return None

    try:
        logger.info("Calling Claude API for strategy analysis...")
        client = Anthropic(api_key=api_key)

        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            max_tokens=4096,
            temperature=0.7,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )

        # Extract text from response
        if response.content and len(response.content) > 0:
            analysis_text = response.content[0].text
            logger.info(f"Received AI analysis ({len(analysis_text)} characters)")
            return analysis_text
        else:
            logger.error("Empty response from Claude API")
            return None

    except Exception as e:
        logger.error(f"Error calling Claude API: {e}")
        logger.error("Please verify your ANTHROPIC_API_KEY is valid and you have API credits")
        return None


def save_report_to_markdown(analysis: str, aggregated_context: Dict, data_type: str, output_path: Path) -> bool:
    """
    Save AI analysis report to markdown file.

    Args:
        analysis: AI-generated analysis text
        aggregated_context: Aggregated strategy data
        data_type: Either 'backtest' or 'discovery'
        output_path: Path where markdown file should be saved

    Returns:
        True if successful, False otherwise
    """
    try:
        # Create output directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Build markdown report
        md_content = "# AI Strategy Analysis Report\n\n"
        md_content += f"**Generated**: {Path(output_path).stem}\n"
        md_content += f"**Data Type**: {data_type.capitalize()}\n"
        md_content += f"**Total Strategies**: {aggregated_context.get('count', 0)}\n\n"

        md_content += "---\n\n"
        md_content += "## Portfolio Summary\n\n"
        md_content += f"- **Total Strategies**: {aggregated_context.get('count', 0)}\n"
        md_content += f"- **Profitable Strategies**: {aggregated_context.get('profitable_strategies', 0)}\n"

        if data_type == 'backtest':
            md_content += f"- **Total Trades**: {aggregated_context.get('total_trades', 0)}\n"
            md_content += f"- **Average Win Rate**: {aggregated_context.get('avg_win_rate', 0):.2%}\n"
            md_content += f"- **Average Profit Factor**: {aggregated_context.get('avg_profit_factor', 0):.2f}\n"
            md_content += f"- **Average Sharpe Ratio**: {aggregated_context.get('avg_sharpe_ratio', 0):.2f}\n"
        else:
            md_content += f"- **Total Signals**: {aggregated_context.get('total_signals', 0)}\n"
            md_content += f"- **Average Win Rate**: {aggregated_context.get('avg_win_rate', 0):.2%}\n"
            md_content += f"- **Average Discovery Score**: {aggregated_context.get('avg_score', 0):.2f}\n"

        md_content += "\n---\n\n"
        md_content += "## AI Analysis\n\n"
        md_content += analysis
        md_content += "\n\n---\n\n"
        md_content += "*Generated by MT5-AlgoLab AI Strategy Analyzer*\n"

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(md_content)

        logger.info(f"Markdown report saved to: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Error saving markdown report: {e}")
        return False


def save_data_to_json(aggregated_context: Dict, analysis: str, output_path: Path) -> bool:
    """
    Save aggregated context and analysis to JSON file.

    Args:
        aggregated_context: Aggregated strategy data
        analysis: AI-generated analysis text
        output_path: Path where JSON file should be saved

    Returns:
        True if successful, False otherwise
    """
    try:
        # Create output directory if it doesn't exist
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Build JSON structure
        output_data = {
            'summary': {
                'count': aggregated_context.get('count', 0),
                'profitable_strategies': aggregated_context.get('profitable_strategies', 0),
                'data_type': aggregated_context.get('data_type', 'unknown')
            },
            'ai_analysis': analysis,
            'aggregated_metrics': {}
        }

        # Add type-specific metrics
        if aggregated_context.get('data_type') == 'backtest':
            output_data['aggregated_metrics'] = {
                'total_trades': aggregated_context.get('total_trades', 0),
                'avg_win_rate': aggregated_context.get('avg_win_rate', 0),
                'avg_profit_factor': aggregated_context.get('avg_profit_factor', 0),
                'avg_sharpe_ratio': aggregated_context.get('avg_sharpe_ratio', 0)
            }
        else:
            output_data['aggregated_metrics'] = {
                'total_signals': aggregated_context.get('total_signals', 0),
                'avg_win_rate': aggregated_context.get('avg_win_rate', 0),
                'avg_score': aggregated_context.get('avg_score', 0)
            }

        # Include strategy details
        output_data['strategies'] = aggregated_context.get('strategies', [])

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(output_data, f, indent=2)

        logger.info(f"JSON data saved to: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Error saving JSON data: {e}")
        return False


def print_console_report(aggregated_context: Dict, analysis: str, data_type: str):
    """
    Print formatted analysis report to console.

    Args:
        aggregated_context: Aggregated strategy data
        analysis: AI-generated analysis text
        data_type: Either 'backtest' or 'discovery'
    """
    print("\n" + "="*60)
    print("AI STRATEGY ANALYSIS REPORT")
    print("="*60)

    print(f"\n[Portfolio Summary]")
    print(f"  Total Strategies:       {aggregated_context.get('count', 0)}")
    print(f"  Profitable Strategies:  {aggregated_context.get('profitable_strategies', 0)}")

    if data_type == 'backtest':
        print(f"  Total Trades:           {aggregated_context.get('total_trades', 0)}")
        print(f"  Average Win Rate:       {aggregated_context.get('avg_win_rate', 0):.2%}")
        print(f"  Average Profit Factor:  {aggregated_context.get('avg_profit_factor', 0):.2f}")
        print(f"  Average Sharpe Ratio:   {aggregated_context.get('avg_sharpe_ratio', 0):.2f}")
    else:
        print(f"  Total Signals:          {aggregated_context.get('total_signals', 0)}")
        print(f"  Average Win Rate:       {aggregated_context.get('avg_win_rate', 0):.2%}")
        print(f"  Average Discovery Score: {aggregated_context.get('avg_score', 0):.2f}")

    print(f"\n[AI Analysis]")
    print("-" * 60)
    print(analysis)
    print("-" * 60)
    print("\n" + "="*60)


def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="AI-Powered Strategy Analysis - Generate AI insights for trading strategies",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Analyze by category and timeframe
  python execution/analyze_strategy_with_ai.py --category crypto --timeframe H1

  # Analyze specific file
  python execution/analyze_strategy_with_ai.py --file StrategyFactory/reports/backtest_results_crypto_H1.json

  # Save report to markdown file
  python execution/analyze_strategy_with_ai.py --category crypto --timeframe H1 --output ./output/ai_analysis/report.md
        """
    )

    # Input source options (mutually exclusive)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument(
        '--category',
        type=str,
        help='Strategy category (crypto, commodities, indices, spot_fx_tier1, etc.)'
    )
    input_group.add_argument(
        '--file',
        type=str,
        help='Direct path to backtest results JSON file'
    )

    # Optional arguments
    parser.add_argument(
        '--timeframe',
        type=str,
        help='Timeframe (H1, H4, D1) - required when using --category'
    )
    parser.add_argument(
        '--output',
        type=str,
        help='Optional output file path for saving analysis report (markdown format)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Validate that timeframe is provided when category is used
    if args.category and not args.timeframe:
        parser.error("--timeframe is required when using --category")

    # Set logging level based on verbosity
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.setLevel(logging.DEBUG)

    return args


def main():
    """Main entry point for AI strategy analysis."""
    args = parse_arguments()

    logger.info("="*60)
    logger.info("AI-Powered Strategy Analysis")
    logger.info("="*60)

    # Determine input file path
    if args.file:
        input_file = Path(args.file)
        logger.info(f"Analyzing file: {input_file}")
    else:
        # Construct file path from category and timeframe
        input_file = PROJECT_ROOT / f"StrategyFactory/reports/backtest_results_{args.category}_{args.timeframe}.json"
        logger.info(f"Analyzing {args.category} - {args.timeframe}")
        logger.info(f"Source file: {input_file}")

    # Load strategy data
    result = load_strategy_data(input_file)
    if result is None:
        logger.error("Failed to load strategy data. Exiting.")
        sys.exit(1)

    strategies, data_type = result
    if not strategies:
        logger.error("No strategies found in the input file. Exiting.")
        sys.exit(1)

    logger.info(f"Loaded {len(strategies)} {data_type} strategies successfully")

    # Extract and aggregate strategy contexts
    aggregated_context = aggregate_strategy_contexts(strategies, data_type)
    logger.info(f"Extracted context for {aggregated_context['count']} strategies")
    logger.info(f"Profitable strategies: {aggregated_context.get('profitable_strategies', 0)}")

    if data_type == 'backtest':
        logger.info(f"Total trades: {aggregated_context.get('total_trades', 0)}")
        logger.info(f"Average win rate: {aggregated_context.get('avg_win_rate', 0):.2%}")
        logger.info(f"Average profit factor: {aggregated_context.get('avg_profit_factor', 0):.2f}")
        logger.info(f"Average Sharpe ratio: {aggregated_context.get('avg_sharpe_ratio', 0):.2f}")
    else:
        logger.info(f"Total signals: {aggregated_context.get('total_signals', 0)}")
        logger.info(f"Average win rate: {aggregated_context.get('avg_win_rate', 0):.2%}")
        logger.info(f"Average score: {aggregated_context.get('avg_score', 0):.2f}")

    # Get API key
    api_key = get_anthropic_api_key()
    if not api_key:
        logger.error("Cannot proceed without API key. Please set ANTHROPIC_API_KEY environment variable.")
        logger.error("Add to .env file: ANTHROPIC_API_KEY=your_key_here")
        sys.exit(1)

    # Build analysis prompt
    logger.info("Building analysis prompt...")
    prompt = build_analysis_prompt(aggregated_context, data_type)
    logger.debug(f"Prompt length: {len(prompt)} characters")

    # Call Claude API for analysis
    analysis = analyze_with_claude(prompt, api_key)
    if not analysis:
        logger.error("Failed to generate AI analysis. Exiting.")
        sys.exit(1)

    # Print formatted analysis to console
    print_console_report(aggregated_context, analysis, data_type)

    # Save to file if --output is specified
    if args.output:
        output_path = Path(args.output)

        # Determine output format from file extension
        if output_path.suffix.lower() == '.json':
            # Save as JSON
            success = save_data_to_json(aggregated_context, analysis, output_path)
            if success:
                logger.info(f"JSON report saved to: {output_path}")
            else:
                logger.error("Failed to save JSON report")
        elif output_path.suffix.lower() == '.md':
            # Save as Markdown
            success = save_report_to_markdown(analysis, aggregated_context, data_type, output_path)
            if success:
                logger.info(f"Markdown report saved to: {output_path}")
            else:
                logger.error("Failed to save Markdown report")
        else:
            # Default to markdown if no extension or unknown extension
            md_path = output_path.with_suffix('.md')
            success = save_report_to_markdown(analysis, aggregated_context, data_type, md_path)
            if success:
                logger.info(f"Markdown report saved to: {md_path}")
            else:
                logger.error("Failed to save Markdown report")

    logger.info("\nAnalysis complete!")

    return 0


if __name__ == "__main__":
    sys.exit(main())
