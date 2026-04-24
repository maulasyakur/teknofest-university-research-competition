from dash import Dash, dcc, html, Input, Output, dash_table
import plotly.express as px
import pandas as pd

# Load results (in case running dashboard separately)
df = pd.read_csv('oulad_bottleneck_results.csv')
df['recommendations'] = df['recommendations'].apply(
    lambda x: x if isinstance(x, str) else str(x)
)

# -------------------------------------------------------
# App layout
# -------------------------------------------------------
app = Dash(__name__)

app.layout = html.Div([
    # Header
    html.Div([
        html.H1('E-Learning Bottleneck Detector', style={'color': 'white', 'margin': '0'}),
        html.P('Detecting course design bottlenecks from student behavioral traces',
               style={'color': '#bdc3c7', 'margin': '4px 0 0 0'})
    ], style={'backgroundColor': '#2c3e50', 'padding': '20px 30px'}),

    # Filters
    html.Div([
        html.Div([
            html.Label('Select Module:', style={'fontWeight': 'bold'}),
            dcc.Dropdown(
                id='module-filter',
                options=[{'label': m, 'value': m} for m in sorted(df['code_module'].unique())],
                value=df['code_module'].iloc[0],
                clearable=False
            )
        ], style={'width': '30%', 'display': 'inline-block', 'marginRight': '20px'}),

        html.Div([
            html.Label('Show:', style={'fontWeight': 'bold'}),
            dcc.RadioItems(
                id='show-filter',
                options=[
                    {'label': ' All Activities', 'value': 'all'},
                    {'label': ' Bottlenecks Only', 'value': 'bottleneck'}
                ],
                value='all',
                inline=True
            )
        ], style={'display': 'inline-block'})
    ], style={'padding': '20px 30px', 'backgroundColor': '#ecf0f1'}),

    # KPI Cards
    html.Div(id='kpi-cards', style={'padding': '20px 30px', 'display': 'flex', 'gap': '15px'}),

    # Charts row
    html.Div([
        html.Div([
            dcc.Graph(id='scatter-plot')
        ], style={'width': '55%', 'display': 'inline-block'}),
        html.Div([
            dcc.Graph(id='feature-bar')
        ], style={'width': '44%', 'display': 'inline-block'})
    ], style={'padding': '0 20px'}),

    # Activity table
    html.Div([
        html.H3('Activity Details', style={'padding': '10px 30px 0'}),
        dash_table.DataTable(
            id='activity-table',
            columns=[
                {'name': 'Activity ID',        'id': 'id_site'},
                {'name': 'Type',               'id': 'activity_type'},
                {'name': 'Week',               'id': 'week_from'},
                {'name': 'Drop Rate',          'id': 'completion_drop_rate'},
                {'name': 'Repeated Access',    'id': 'repeated_access_rate'},
                {'name': 'Irregularity',       'id': 'transition_irregularity'},
                {'name': 'Engagement Decay',   'id': 'engagement_decay'},
                {'name': 'Bottleneck',         'id': 'is_bottleneck'},
                {'name': 'Recommendations',    'id': 'recommendations'},
            ],
            style_cell={'fontSize': 12, 'padding': '6px', 'textAlign': 'left'},
            style_header={'backgroundColor': '#2c3e50', 'color': 'white', 'fontWeight': 'bold'},
            style_data_conditional=[{
                'if': {'filter_query': '{is_bottleneck} = 1'},
                'backgroundColor': '#fdecea',
                'color': '#c0392b'
            }],
            page_size=15,
            sort_action='native',
            filter_action='native'
        )
    ], style={'padding': '0 30px 30px'})
])

# -------------------------------------------------------
# Callbacks
# -------------------------------------------------------
@app.callback(
    Output('kpi-cards', 'children'),
    Output('scatter-plot', 'figure'),
    Output('feature-bar', 'figure'),
    Output('activity-table', 'data'),
    Input('module-filter', 'value'),
    Input('show-filter', 'value')
)
def update_dashboard(module, show):
    filtered = df[df['code_module'] == module].copy()
    if show == 'bottleneck':
        filtered = filtered[filtered['is_bottleneck'] == 1]

    total      = len(df[df['code_module'] == module])
    n_bottleneck = int(df[(df['code_module'] == module) & (df['is_bottleneck'] == 1)].shape[0])
    pct        = f"{100 * n_bottleneck / total:.1f}%" if total > 0 else '0%'
    avg_drop   = f"{filtered['completion_drop_rate'].mean():.2f}" if len(filtered) > 0 else 'N/A'

    def kpi_card(title, value, color):
        return html.Div([
            html.P(title, style={'margin': '0', 'fontSize': '13px', 'color': '#7f8c8d'}),
            html.H3(value, style={'margin': '4px 0 0', 'color': color})
        ], style={
            'backgroundColor': 'white', 'padding': '15px 20px',
            'borderRadius': '8px', 'boxShadow': '0 1px 4px rgba(0,0,0,0.1)',
            'minWidth': '150px'
        })

    kpis = [
        kpi_card('Total Activities', str(total), '#2c3e50'),
        kpi_card('Bottleneck Activities', str(n_bottleneck), '#e74c3c'),
        kpi_card('Bottleneck Rate', pct, '#e67e22'),
        kpi_card('Avg Drop Rate', avg_drop, '#8e44ad'),
    ]

    # Scatter plot
    scatter = px.scatter(
        filtered,
        x='completion_drop_rate',
        y='repeated_access_rate',
        color=filtered['is_bottleneck'].map({0: 'Normal', 1: 'Bottleneck'}),
        color_discrete_map={'Normal': '#3498db', 'Bottleneck': '#e74c3c'},
        hover_data=['id_site', 'activity_type', 'week_from'],
        title='Activities: Drop Rate vs Repeated Access',
        labels={'completion_drop_rate': 'Completion Drop Rate', 'repeated_access_rate': 'Repeated Access Rate'}
    )
    scatter.update_layout(legend_title='Status')

    # Feature importance bar
    feat_means = filtered[feature_cols].mean().sort_values(ascending=True)
    bar = px.bar(
        x=feat_means.values,
        y=feat_means.index,
        orientation='h',
        title='Average Indicator Values (filtered view)',
        labels={'x': 'Mean Value', 'y': 'Indicator'},
        color=feat_means.values,
        color_continuous_scale='RdYlGn_r'
    )
    bar.update_layout(coloraxis_showscale=False)

    # Table
    table_cols = ['id_site', 'activity_type', 'week_from',
                  'completion_drop_rate', 'repeated_access_rate',
                  'transition_irregularity', 'engagement_decay',
                  'is_bottleneck', 'recommendations']
    table_data = filtered[table_cols].round(3).to_dict('records')

    return kpis, scatter, bar, table_data

# -------------------------------------------------------
# Launch
# -------------------------------------------------------
if __name__ == '__main__':
    app.run(debug=True, jupyter_mode='inline')